#!/usr/bin/env python3
"""Exercise production backup metadata labels, legacy files and cached lookup."""
from pathlib import Path
import subprocess,tempfile
root=Path(__file__).resolve().parents[1]
s=(root/'src/device/app.cpp').read_text()
fn=s[s.index('String backupDisplayName('):s.index('// Download name for an exported file:')]
fn=fn.replace("path.substring(path.lastIndexOf('/')+1)","path.substr(path.rfind('/')+1)").replace("base.lastIndexOf('.')","int(base.rfind('.'))").replace('base.substring(0,dot)','base.substr(0,dot)').replace('.isEmpty()', '.empty()')
headers=next((root/'.pio/libdeps').glob('*/ArduinoJson/src/ArduinoJson.h'))
with tempfile.TemporaryDirectory(prefix='fm1-backup-label-') as name:
 p=Path(name)
 (p/'main.cpp').write_text(r'''
#include <ArduinoJson.h>
#include <string>
#include <vector>
#include <cassert>
#include <iostream>
#include <cstring>
using String=std::string;
constexpr int FILE_READ=0;
struct File{String bytes;size_t pos=0;operator bool()const{return !bytes.empty();}size_t size(){return bytes.size();}int read(){return pos<bytes.size()?(unsigned char)bytes[pos++]:-1;}size_t readBytes(char* p,size_t n){size_t copied=0;while(copied<n && pos<bytes.size())p[copied++]=bytes[pos++];return copied;}void close(){}};
struct Disk{String metadata;File open(const String& path,int){assert(path=="/fm1/backups/backup-1.json");return {metadata};}}storage,*disk=&storage;
uint32_t favoriteGeneration=0;unsigned lookups=0;
String firmwareNameForIdentity(Disk&,const String& identity){++lookups;return identity=="FM-1_727"?"Skiff":"";}
String clipped(String value,size_t limit){return value.substr(0,limit);}
'''+fn+r'''
int main(){
 storage.metadata=R"({"firmware":"FM-1_727"})";
 auto expected="Skiff (FM-1_727) - version unknown - backup-1";
 assert(backupDisplayName("/fm1/backups/backup-1.bin")==expected);
 assert(backupDisplayName("/fm1/backups/backup-1.json")==expected && lookups==1);
 ++favoriteGeneration;assert(backupDisplayName("/fm1/backups/backup-1.bin")==expected && lookups==2);
 storage.metadata=R"({"firmware":"FM-1_727","firmwareName":"Skiff \"test\""})";
 assert(backupDisplayName("/fm1/backups/backup-1.bin")=="Skiff \"test\" (FM-1_727) - version unknown - backup-1" && lookups==2);
 storage.metadata=R"({"firmware":"unlisted"})";
 assert(backupDisplayName("/fm1/backups/backup-1.bin")=="unlisted - version unknown - backup-1");
 for(auto metadata:{String("{}"),String("invalid"),String(4097,'x'),String()}){storage.metadata=metadata;assert(backupDisplayName("/fm1/backups/backup-1.bin")=="backup-1");}
 std::cout<<"Backup labels: legacy/current metadata, escaped names, unknown identity/version, missing/oversized metadata and cached catalogue lookup passed\n";
}
''')
 subprocess.run(['c++','-std=c++17','-Wall','-Wextra','-Werror','-I'+str(headers.parent),str(p/'main.cpp'),'-o',str(p/'test')],check=True)
 subprocess.run([str(p/'test')],check=True)
