#!/usr/bin/env python3
"""Exercise production export names with normal and maximum-length metadata."""
from pathlib import Path
import subprocess,tempfile
root=Path(__file__).resolve().parents[1]
s=(root/'src/device/app.cpp').read_text()
fn=s[s.index('String safeId('):s.index('bool safePath(')]+s[s.index('String exportName('):s.index('const char* exportContentType(')]
with tempfile.TemporaryDirectory(prefix='fm1-export-') as name:
 p=Path(name)
 (p/'main.cpp').write_text(r'''
#include <string>
#include <iostream>
#include <cctype>
#include <cassert>
class String:public std::string{public:using std::string::string;String(std::string v):std::string(v){}size_t length()const{return size();}bool isEmpty()const{return empty();}int lastIndexOf(char c)const{auto n=rfind(c);return n==npos?-1:int(n);}String substring(unsigned a,unsigned b=~0u)const{if(a>size())return "";return substr(a,b==~0u?npos:b-a);}bool startsWith(const char* v)const{return rfind(v,0)==0;}void remove(size_t at){erase(at);}void replace(char a,char b){for(char& c:*this)if(c==a)c=b;}};
struct Entry{String name,version;};Entry entry;
struct Ref{String localPath;};size_t entryCount=1;Ref entryIndex[]={{"/fm1/packages/hash.fwsc"}};
Entry readEntry(size_t){return entry;}
String backupDisplayName(const String&){return "Skiff FM-1_727 version unknown backup-1";}
'''+fn+r'''
int main(){
 for(auto name:{String("Normal firmware"),String(80,'n'),String("bad\"\r\nheader")}){
  entry={name,String(40,'v')};auto out=exportName(entryIndex[0].localPath);
  assert(out.size()>=5&&out.substr(out.size()-5)==".fwsc");
  for(char c:out)assert(isalnum((unsigned char)c)||c=='.'||c=='_'||c=='-');
 }
 assert(exportName("/fm1/backups/backup-1.bin")=="fm1-Skiff-FM-1_727-version-unknown-backup-1.bin");
 assert(exportName("/fm1/logs/session-1.txt")=="fm1-session-1.txt");
 std::cout<<"Export names: preserve package/backup/log extensions and sanitize headers\n";
}
''')
 subprocess.run(['c++','-std=c++17','-Wall','-Wextra','-Werror',str(p/'main.cpp'),'-o',str(p/'test')],check=True)
 subprocess.run([str(p/'test')],check=True)
