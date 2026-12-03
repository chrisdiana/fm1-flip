#pragma once
#include <Arduino.h>
#include <FS.h>

namespace device {
// Caller has validated and hashed the new package. Keep the old file until
// both the new metadata and package are committed. A power cut may leave both
// versions, but must never remove the only complete package.
inline bool commitPackageReplacement(fs::FS& fs,const String& pending,const String& target,
                                     const String& oldPath,const String& metadata,bool reuse,
                                     String& error,String& warning) {
 if(target==oldPath){error="Update filename conflicts with the saved package; old copy retained";return false;}
 if((reuse&&!fs.exists(target))||(!reuse&&fs.exists(target))){error="Saved update file changed; old copy retained";return false;}
 String side=target+".json",part=side+".part";
 File out=fs.open(part,FILE_WRITE);
 if(!out){error="Cannot create update metadata; old copy retained";return false;}
 bool written=out.print(metadata)==metadata.length();out.close();
 if(!written){fs.remove(part);error="Cannot save update metadata; old copy retained";return false;}
 if(fs.exists(side)&&!fs.remove(side)){fs.remove(part);error="Cannot replace update metadata; old copy retained";return false;}
 if(!fs.rename(part,side)){fs.remove(part);error="Cannot commit update metadata; old copy retained";return false;}
 if(!reuse&&(fs.exists(target)||!fs.rename(pending,target))){fs.remove(side);error="Cannot commit updated package; old copy retained";return false;}
 if(!fs.remove(oldPath))warning="Updated package saved; old copy could not be removed";
 else if(fs.exists(oldPath+".json")&&!fs.remove(oldPath+".json"))warning="Updated package saved; old metadata could not be removed";
 return true;
}
}
