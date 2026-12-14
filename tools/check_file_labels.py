#!/usr/bin/env python3
"""Exercise production firmware/file association without reading package bytes."""
from pathlib import Path
import subprocess,tempfile
root=Path(__file__).resolve().parents[1]
s=(root/'src/device/app.cpp').read_text()
fn=s[s.index('void describeStoredFile('):s.index('bool setHotspot(')]
fn=fn.replace("path.substring(path.lastIndexOf('/')+1)","path.substr(path.rfind('/')+1)").replace('path.startsWith(', 'starts(path,').replace('path.endsWith(', 'ends(path,').replace('package.remove(', 'package.erase(')
headers=next((root/'.pio/libdeps').glob('*/ArduinoJson/src/ArduinoJson.h'))
with tempfile.TemporaryDirectory(prefix='fm1-file-label-') as name:
 p=Path(name)
 (p/'main.cpp').write_text(r'''
#include <string>
#include <iostream>
#include <cassert>
#include <ArduinoJson.h>
using String=std::string;
bool starts(const String& text,const String& prefix){return text.rfind(prefix,0)==0;}
bool ends(const String& text,const String& suffix){return text.size()>=suffix.size()&&text.compare(text.size()-suffix.size(),suffix.size(),suffix)==0;}
struct Ref{String localPath;};Ref entryIndex[]={{""},{"/fm1/packages/hash.fwsc"},{"/fm1/packages/older.fwsc"}};size_t entryCount=3,reads=0;
String backupDisplayName(const String&){return "Skiff (FM-1_727) - version unknown - backup-1";}
struct Entry{String name,version,author;};
Entry readEntry(size_t index){++reads;assert(index!=0);return {"Example firmware",index==1?"2.0":"1.0","Maker"};}
'''+fn+r'''
int main(){
 JsonDocument row;
 describeStoredFile(row.to<JsonObject>(),"/fm1/packages/hash.fwsc");
 assert(row["name"]=="Example firmware"&&row["version"]=="2.0"&&row["deletablePackage"]==true);
 assert(row["packagePath"]=="/fm1/packages/hash.fwsc"&&row["kind"]=="Firmware package");
 describeStoredFile(row.to<JsonObject>(),"/fm1/packages/hash.fwsc.json");
 assert(row["name"]=="Example firmware"&&row["version"]=="2.0"&&row["deletablePackage"]==false&&row["kind"]=="Firmware metadata");
 describeStoredFile(row.to<JsonObject>(),"/fm1/packages/older.fwsc");
 assert(row["version"]=="1.0"); // Label the saved version, not another release with the same project name.
 describeStoredFile(row.to<JsonObject>(),"/fm1/packages/manual.fwsc");
 assert(row["name"]=="manual.fwsc"&&row["version"]==""&&row["deletablePackage"]==true);
 describeStoredFile(row.to<JsonObject>(),"/fm1/logs/session-1.txt");assert(row["kind"]=="Session log"&&!row["deletablePackage"].as<bool>());
 describeStoredFile(row.to<JsonObject>(),"/fm1/backups/backup-1.json");assert(row["kind"]=="Backup metadata" && row["name"]=="Skiff (FM-1_727) - version unknown - backup-1");
 assert(reads==3);
 std::cout<<"File labels: saved names/versions, associated metadata, manual files, logs/backups and package deletion flags passed\n";
}
''')
 subprocess.run(['c++','-std=c++17','-Wall','-Wextra','-Werror','-I'+str(headers.parent),str(p/'main.cpp'),'-o',str(p/'test')],check=True)
 subprocess.run([str(p/'test')],check=True)
