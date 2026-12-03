#!/usr/bin/env python3
"""Exercise production replacement commits with filesystem failures."""
from pathlib import Path
import subprocess,tempfile
root=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix='fm1-update-') as name:
 p=Path(name)
 (p/'Arduino.h').write_text('''#pragma once
#include <string>
using String=std::string;
''')
 (p/'FS.h').write_text(r'''#pragma once
#include "Arduino.h"
#include <map>
#include <memory>
constexpr int FILE_WRITE=1;
namespace fs {
struct State{std::map<String,String> files;String failRename,failRemove;bool failOpen=false,shortWrite=false;};
struct File{std::shared_ptr<State> s;String path;explicit operator bool()const{return bool(s);}size_t print(const String& text){size_t n=s->shortWrite?text.size()/2:text.size();s->files[path]=text.substr(0,n);return n;}void close(){}};
struct FS{std::shared_ptr<State> s=std::make_shared<State>();File open(const String& path,int){if(s->failOpen)return {};s->files[path]="";return {s,path};}bool exists(const String& path){return s->files.count(path);}bool remove(const String& path){if(path==s->failRemove)return false;return s->files.erase(path);}bool rename(const String& a,const String& b){if(b==s->failRename||!exists(a)||exists(b))return false;s->files[b]=s->files[a];s->files.erase(a);return true;}};
}
using File=fs::File;
''')
 header=(root/'include/device/package_update.h').read_text()
 (p/'package_update.h').write_text(header)
 (p/'main.cpp').write_text(r'''
#include "package_update.h"
#include <cassert>
#include <iostream>
int main(){
 for(int scenario=0;scenario<10;++scenario){
  fs::FS disk;auto& s=*disk.s;s.files["old.fwsc"]="old image";s.files["old.fwsc.json"]="old metadata";s.files["new.fwsc.part"]="new image";
  bool reuse=scenario==6||scenario==9;if(scenario==6)s.files["new.fwsc"]="new image";
  if(scenario==8){s.files["new.fwsc"]="other image";s.files["new.fwsc.json"]="other metadata";}
  if(scenario==1)s.failOpen=true;
  if(scenario==2)s.shortWrite=true;
  if(scenario==3)s.failRename="new.fwsc.json";
  if(scenario==4)s.failRename="new.fwsc";
  if(scenario==5)s.failRemove="old.fwsc";
  String error,warning;
  bool ok=device::commitPackageReplacement(disk,"new.fwsc.part",scenario==7?"old.fwsc":"new.fwsc","old.fwsc","new metadata",reuse,error,warning);
  assert(ok==(scenario==0||scenario==5||scenario==6));
  if(scenario==8)assert(s.files["new.fwsc.json"]=="other metadata");
  if(!ok){assert(s.files["old.fwsc"]=="old image"&&s.files["old.fwsc.json"]=="old metadata");assert(!error.empty());}
  else{assert(s.files["new.fwsc"]=="new image"&&s.files["new.fwsc.json"]=="new metadata");if(scenario==5)assert(!warning.empty()&&disk.exists("old.fwsc"));else assert(!disk.exists("old.fwsc")&&!disk.exists("old.fwsc.json"));}
 }
 std::cout<<"Package replacement: metadata/create/write/rename failures retain old; reuse and cleanup warning verified\n";
}
''')
 subprocess.run(['c++','-std=c++17','-Wall','-Wextra','-Werror','-I'+str(p),str(p/'main.cpp'),'-o',str(p/'test')],check=True)
 subprocess.run([str(p/'test')],check=True)
