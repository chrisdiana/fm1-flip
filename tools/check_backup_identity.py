#!/usr/bin/env python3
"""Exercise production project identity resolution without guessing versions."""
from pathlib import Path
import subprocess,tempfile
root=Path(__file__).resolve().parents[1]
s=(root/'src/device/catalogue.cpp').read_text()
fn=s[s.index('String compileAssetPattern('):s.index('String hubArtworkUrl(')]
fn+=s[s.index('String firmwareNameForIdentity('):s.rindex('} // namespace device')]
fn=fn.replace('.isEmpty()', '.empty()')
headers=next((root/'.pio/libdeps').glob('*/ArduinoJson/src/ArduinoJson.h'))
with tempfile.TemporaryDirectory(prefix='fm1-backup-identity-') as name:
 p=Path(name)
 (p/'main.cpp').write_text(r'''
#include <ArduinoJson.h>
#include <regex.h>
#include <cstring>
#include <string>
#include <cassert>
#include <iostream>
using String=std::string;
struct File{void close(){}};
namespace fs{struct FS{File open(const char*){return {};}};}
JsonDocument catalogue;bool invalid=false;
template<class Visitor> String scanCatalogue(File&,Visitor visitor){for(JsonObject entry:catalogue.as<JsonArray>())visitor(0,entry);return invalid?"Malformed catalogue":"";}
'''+fn+r'''
int main(){
 fs::FS disk;
 deserializeJson(catalogue,R"json([{"name":"Skiff","identity":"FM-1_726","identity_pattern":"FM-1_7(1[0-4]|2\\d)","version":"2.6"}])json");
 assert(firmwareNameForIdentity(disk,"FM-1_726")=="Skiff");
 assert(firmwareNameForIdentity(disk,"FM-1_727")=="Skiff");
 assert(firmwareNameForIdentity(disk,"prefixFM-1_727").empty());
 assert(firmwareNameForIdentity(disk,"unknown").empty());
 auto duplicate=catalogue.as<JsonArray>().add<JsonObject>();duplicate["name"]="Other";duplicate["identity"]="FM-1_727";
 assert(firmwareNameForIdentity(disk,"FM-1_727").empty());
 invalid=true;assert(firmwareNameForIdentity(disk,"FM-1_726").empty());invalid=false;
 catalogue[0]["identity_pattern"]="(?=unsupported)";
 assert(firmwareNameForIdentity(disk,"FM-1_728").empty());
 std::cout<<"Backup identity: exact/project pattern, newer external build, ambiguity, anchors and invalid metadata passed; release version never inferred\n";
}
''')
 subprocess.run(['c++','-std=c++17','-Wall','-Wextra','-Werror','-I'+str(headers.parent),str(p/'main.cpp'),'-o',str(p/'test')],check=True)
 subprocess.run([str(p/'test')],check=True)
