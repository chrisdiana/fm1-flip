#!/usr/bin/env python3
"""Execute production refresh and commit paths against deterministic failures."""
from pathlib import Path
import subprocess,tempfile
root=Path(__file__).resolve().parents[1]
s=(root/'src/device/catalogue.cpp').read_text()
refresh=s[s.index('String refreshHub('):s.index('String resolveMakerAsset(')].replace('.isEmpty()', '.empty()')
commit=s[s.index('void commitCatalogueCache('):s.index('String scanCatalogue(')]
with tempfile.TemporaryDirectory(prefix='fm1-retry-') as name:
 p=Path(name)
 (p/'main.cpp').write_text(r'''
#include <string>
#include <map>
#include <cstdint>
#include <ctime>
#include <functional>
#include <cassert>
#include <iostream>
using String=std::string;using NetworkProgress=void*;using ScratchSpace=std::function<uint64_t()>;
std::map<String,uint64_t> numbers;std::map<String,String> strings;
time_t nowValue=1800000000;String readiness,response,normalization;bool validCache=true,canOpen=true;int requests=0;
time_t fakeTime(void*){return nowValue;}
#define time fakeTime
struct Preferences{void begin(const char*,bool){}bool remove(const char* k){numbers.erase(k);return true;}String getString(const char* k){return strings[k];}void putString(const char* k,const String& v){strings[k]=v;}uint64_t getULong64(const char* k,int){return numbers[k];}void putULong64(const char* k,uint64_t n){numbers[k]=n;}};
struct File{bool valid=true;operator bool()const{return valid;}void close(){}};
namespace fs{struct FS{File open(const char*){return {true};}File open(const String&,int=0){return {canOpen};}void remove(const String&){} };}
constexpr int FILE_WRITE=1,RAW_LIMIT=100;constexpr char HUB[]="fixture";
String networkPreflight(){return readiness;}String clip(String s,size_t){return s;}
String scanCatalogue(File&){return validCache?"":"Invalid cache";}
String get(fs::FS&,const char*,const String&,int,NetworkProgress,Preferences*,bool,ScratchSpace){++requests;return response;}
String normalize(File&,File&,ScratchSpace){return normalization;}
'''+commit+refresh+r'''
int main(){fs::FS disk;
 numbers["attempt"]=nowValue; // Legacy failed attempt must not block an upgrade.
 for(const char* error:{"Wi-Fi unavailable","HTTP 503","Transfer truncated"}){
  readiness=error==String("Wi-Fi unavailable")?error:"";response=error;
  assert(refreshHub(disk,"pending",nullptr,{})==error);
  assert(numbers["success"]==0);
 }
 readiness="";response="";normalization="Invalid JSON";
 assert(refreshHub(disk,"pending",nullptr,{})==normalization);assert(numbers["success"]==0);
 normalization="";assert(refreshHub(disk,"pending",nullptr,{}).empty());
 assert(numbers["success"]==0); // Validating a pending file is not a committed refresh.
 assert(refreshHub(disk,"pending",nullptr,{}).empty()); // Failed commit can retry.
 commitCatalogueCache();assert(numbers["success"]==uint64_t(nowValue));
 int before=requests;assert(refreshHub(disk,"pending",nullptr,{}).find("24 hours")!=String::npos);assert(requests==before);
 nowValue+=86400;response="NOT_MODIFIED";
 assert(refreshHub(disk,"pending",nullptr,{})=="NOT_MODIFIED");assert(numbers["success"]==uint64_t(nowValue));
 numbers["success"]=0;validCache=false;
 assert(refreshHub(disk,"pending",nullptr,{})!="NOT_MODIFIED");assert(numbers["success"]==0);
 std::cout<<"Refresh: failed preflight/HTTP/transfer/normalization/commit retry; legacy lockout ignored; committed and 304 successes daily\n";
}
''')
 subprocess.run(['c++','-std=c++17','-Wall','-Wextra','-Werror',str(p/'main.cpp'),'-o',str(p/'test')],check=True)
 subprocess.run([str(p/'test')],check=True)
