#!/usr/bin/env python3
"""Run production project matching and update admission without network writes."""
from pathlib import Path
import subprocess,tempfile
root=Path(__file__).resolve().parents[1]
s=(root/'src/device/app.cpp').read_text()
safe=s[s.index('String safeId('):s.index('bool safePath(')]
lookup=s[s.index('bool catalogueReleaseOlder('):s.index('void networkJob(')]
lookup=lookup.replace('.isEmpty()', '.empty()').replace('expected.equalsIgnoreCase(hash)','sameHash(expected,hash)')
plan=s[s.index(' String error,warning;',s.index('void networkJob(')):s.index(' String pending=',s.index('void networkJob('))]
plan=plan.replace('.isEmpty()', '.empty()').replace('job.hash.equalsIgnoreCase(oldHash)','sameHash(job.hash,oldHash)').replace('hashStoredPackage(job.path).equalsIgnoreCase(job.hash)','sameHash(hashStoredPackage(job.path),job.hash)')
headers=next((root/'.pio/libdeps').glob('*/ArduinoJson/src/ArduinoJson.h'))
with tempfile.TemporaryDirectory(prefix='fm1-update-plan-') as name:
 p=Path(name)
 (p/'main.cpp').write_text(r'''
#include <string>
#include <map>
#include <cctype>
#include <cstring>
#include <algorithm>
#include <functional>
#include <cassert>
#include <iostream>
#include <ArduinoJson.h>
using String=std::string;
bool sameHash(const String& a,const String& b){return a.size()==b.size()&&std::equal(a.begin(),a.end(),b.begin(),[](char x,char y){return tolower(x)==tolower(y);});}
struct File{String bytes;size_t at=0;bool valid=false;explicit operator bool()const{return valid;}size_t size(){return bytes.size();}int read(){return at<bytes.size()?(uint8_t)bytes[at++]:-1;}size_t readBytes(char* out,size_t n){size_t count=0;while(count<n){int c=read();if(c<0)break;out[count++]=c;}return count;}void close(){}};
struct Disk{std::map<String,String> files;File open(const String& p){auto i=files.find(p);return i==files.end()?File{}:File{i->second,0,true};}bool exists(const String& p){return files.count(p);}}storage,*disk=&storage;
String catalogueError;
String scanCatalogue(File& f,std::function<void(uint32_t,JsonObject)> visit){JsonDocument doc;if(deserializeJson(doc,f))return "Invalid JSON";for(JsonObject e:doc["entries"].as<JsonArray>())visit(1,e);return catalogueError;}
'''+safe+lookup+r'''
String oldHash(64,'a'),newHash(64,'b'),networkError,refreshError,resolveError,stage;
bool reusedHashValid=true,finished=false,ready=false;
struct Flag{bool value=false;bool load(){return value;}void store(bool v){value=v;}}jobCancel,reload;
struct Job{bool update=true;String oldPath="old",path="old",id,url,hash,metadata;}job;
int resolutions=0;
void jobStatus(const String& title,const String&){stage=title;}
void finishWorker(){finished=true;}
String hashStoredPackage(const String& path){return path=="old"?oldHash:(reusedHashValid?newHash:String(64,'c'));}
String networkPreflight(){return networkError;}
bool refreshCatalogueForUpdate(String& error){error=refreshError;return error.empty();}
String resolveMakerAsset(Disk&,const String&,String& url,String& hash,String& metadata,void(*)(const String&,const String&)){++resolutions;url="maker";hash=newHash;metadata="{\"date\":\"2026-11-01\"}";return resolveError;}
String fileId(const String&){return "new-file";}
void planUpdate(){
'''+plan+r'''
 if(!ok){stage="Failed";return;}ready=true;
}
void fixture(){storage.files.clear();catalogueError="";storage.files["/fm1/catalogue.json"]="{\"entries\":[{\"id\":\"maker\",\"sha256\":\""+oldHash+"\"}]}";}
int main(){
 fixture();assert(savedPackageProject("old",oldHash)=="maker"); // No sidecar needed for an exact catalogue hash.
 storage.files["old.json"]="{\"id\":\"saved-project\",\"sha256\":\""+oldHash+"\"}";
 assert(savedPackageProject("old",oldHash)=="saved-project"); // Project survives catalogue moving to a newer hash.
 assert(savedPackageProject("old",newHash).empty()); // Neither filename nor mismatched sidecar proves identity.
 storage.files["old.json"]="{invalid";assert(savedPackageProject("old",oldHash)=="maker");
 catalogueError="Invalid catalogue";assert(savedPackageProject("old",oldHash).empty());
 for(int scenario=0;scenario<9;++scenario){
  fixture();job={};stage="";networkError=refreshError=resolveError="";oldHash=String(64,'a');newHash=String(64,'b');
  jobCancel.value=false;reload.value=false;reusedHashValid=true;finished=ready=false;resolutions=0;
  if(scenario==1)newHash=oldHash;
  if(scenario==2)networkError="Offline";
  if(scenario==3)refreshError="Refresh failed";
  if(scenario==4)resolveError="No supported maker release";
  if(scenario==5)jobCancel.value=true;
  if(scenario>=6){storage.files["/fm1/packages/new-file.fwsc"]="saved latest";reusedHashValid=scenario==6;}
  if(scenario==8)storage.files["old.json"]="{\"id\":\"maker\",\"sha256\":\""+oldHash+"\",\"date\":\"2026-12-03\"}";
  planUpdate();
  assert(ready==(scenario==0||scenario==6));
  if(scenario==8)assert(finished&&stage=="Saved version is newer");
  if(scenario==1)assert(finished&&stage=="Up to date"&&reload.value);
  if(scenario==2||scenario==3)assert(resolutions==0);
 }
 std::cout<<"Update selection: exact identity, latest/same hash, offline/refresh/resolver/cancel failures and verified existing download passed\n";
}
''')
 subprocess.run(['c++','-std=c++17','-Wall','-Wextra','-Werror','-I'+str(headers.parent),str(p/'main.cpp'),'-o',str(p/'test')],check=True)
 subprocess.run([str(p/'test')],check=True)
