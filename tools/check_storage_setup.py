#!/usr/bin/env python3
"""Exercise actual setup input/confirmation and USB status with native adapters."""
from pathlib import Path
import subprocess
root=Path(__file__).resolve().parents[1];out=root/'.cache/storage-setup-check';out.mkdir(exist_ok=True)
stub=r'''
#include <string>
#include <vector>
#include <cstdint>
#include <iostream>
struct String:std::string{using std::string::string;String(std::string s):std::string(s){}String(unsigned long n):std::string(std::to_string(n)){}int lastIndexOf(char c)const{auto p=rfind(c);return p==npos?-1:int(p);}String substring(size_t start)const{return substr(start);}};
enum class LocalPage{Home,Wifi,Backups,BackupActions,History,Setup,WebUi,Info,Storage,StoragePackages};
enum class LocalConfirmation{None,Format,DeleteBackup,DeletePackage,DeleteLogs,EraseAll};
LocalPage localPage=LocalPage::Home;LocalConfirmation localConfirmation=LocalConfirmation::None;
bool networkPrompt=false,networkWaiting=false,wifiConnecting=false,confirmInstall=false,searchPicker=false,homeMenu=true,actionMenu=true,dirty=false,wifiEnabled=false,apEnabled=false,detail=false,localReview=false,localHeldFired=false,localReleased=false,storageReady=false,exportActive=false;
uint32_t localHeldSince=0;bool savedOnly=false;size_t selected=0;size_t homeIndex=0,actionIndex=0,hotspotSelected=0,backupAction=0,packageSelected=0,detailOffset=0;int mainTab=0,menuActions=0,formats=0,loads=0;
String localConfirmationPath,notice;
struct {bool load(){return false;}}jobBusy;
struct Status{bool busy=false;};Status transportStatus(){return {};}
struct {bool active(){return false;}}pendingAction;
struct Disk{bool mkdir(const char*){return true;}}storage,*disk=&storage;
bool formatOk=true,infoShown=false;
struct {bool format(){++formats;return formatOk;}bool begin(bool){return true;}}LittleFS;
void loadCatalogue(){++loads;}
namespace local{enum class EditorResult{None,Done,Cancelled};}
struct{local::EditorResult choose(){return local::EditorResult::None;}}textEditor;
std::vector<int> backupChoices;struct PackageChoice{String path;};std::vector<PackageChoice> packageChoices;
void chooseNetworkPrompt(){}void backLocal(){}void completeEditor(){}void chooseAction();bool setWifiPower(bool){return true;}bool setHotspot(bool){return true;}void showLocalInfo(const String&,const String&){infoShown=true;}String webAccessDetails(){return {};}
void chooseWifi(){}void chooseBackupAction(){}void chooseStorageAction(){}void openHistory(){}void openActionMenu(bool){}
struct BackupChoice{String path;uint32_t size,number;};
namespace ui{struct Frame{bool wifiConnected=false,connected=false;String right;};}
enum class TransportMode{Unknown,Rom,Disconnected};struct TransportStatus{TransportMode mode=TransportMode::Disconnected;bool firmwareLive=false;};
constexpr int WL_CONNECTED=3;struct{int status(){return WL_CONNECTED;}}WiFi;
'''
for ref in ['working tree']:
 src=(root/'src/device/local_app.inc').read_text()
 app=(root/'src/device/app.cpp').read_text()
 arm=src[src.index('void armLocalConfirmation(LocalConfirmation action, const String& path ='):src.index('void chooseBackupAction()')]
 activate=src[src.index('void activateLocal()'):src.index('String actionSubtitle(')]
 confirm=src[src.index('void completeLocalConfirmation()'):src.index(' else if (localConfirmation == LocalConfirmation::DeleteBackup)')]+ '\n}\n'
 frame=src[src.index('    ui::Frame frame;',src.index('ui::Frame buildLocalFrame(')):src.index('#ifdef FM1_CARDPUTER',src.index('ui::Frame buildLocalFrame('))]
 boot=app[app.index('else { notice="Storage setup needed";'):app.index('\n',app.index('else { notice="Storage setup needed";'))]
 tabs=src[src.index('void setMainTab('):src.index('void openEditor(')]
 choose=app[app.index('void chooseAction() {'):app.index('    case 2:',app.index('void chooseAction() {'))]+'default:break;}}\n'
 render=src[src.index('ui::Frame buildLocalFrame('):]
 setup=render[render.index('if (localPage == LocalPage::Setup ||'):].split(' {',1)[0]
 setup=setup[len('if ('):-1]
 # Retain the exact mount-failure branch from appSetup, without running any filesystem operation.
 program=stub+arm+tabs+choose+activate+confirm+'\nui::Frame statusFrame(const TransportStatus& transport){\n'+frame+'return frame;}\nvoid failMount(){if(storageReady){}'+boot+'}\n'+r'''
int main(){
 failMount();
 if(actionMenu || localPage!=LocalPage::Setup)return 1;
 activateLocal();
 if(localConfirmation!=LocalConfirmation::Format || formats!=0)return 2;
 completeLocalConfirmation();
 if(!storageReady || formats!=1 || loads!=1)return 3;
 storageReady=false;localConfirmation=LocalConfirmation::None;localPage=LocalPage::Home;mainTab=0;actionMenu=false;
 bool setupVisible=SETUP_EXPRESSION;
 activateLocal();
 if(!setupVisible || localConfirmation!=LocalConfirmation::Format || formats!=1)return 4;
 completeLocalConfirmation();
 if(!storageReady || formats!=2 || loads!=2)return 5;
 // An already mounted filesystem must never be reformatted by this action.
 completeLocalConfirmation();if(formats!=2)return 10;
 storageReady=false;formatOk=false;completeLocalConfirmation();
 if(formats!=3 || storageReady || !infoShown)return 11;
 wifiEnabled=true;TransportStatus disconnected;
 auto frame=statusFrame(disconnected);
 if(!frame.wifiConnected || frame.connected || frame.right!="NO FM-1")return 6;
 disconnected.mode=TransportMode::Unknown;
 if(statusFrame(disconnected).connected)return 7;
 disconnected.mode=TransportMode::Rom;
 if(!statusFrame(disconnected).connected || statusFrame(disconnected).right!="USB ROM")return 8;
 disconnected.mode=TransportMode::Unknown;disconnected.firmwareLive=true;
 if(!statusFrame(disconnected).connected || statusFrame(disconnected).right!="USB LIVE")return 9;
 std::cout<<"Storage initialization: startup and fallback screens arm confirmation before formatting; Wi-Fi and FM-1 USB status independent\n";

}
'''
 program=program.replace("SETUP_EXPRESSION",setup)
 source=out/(ref.replace('.','_')+'.cpp');source.write_text(program)
 binary=source.with_suffix('')
 subprocess.run(['c++','-std=c++17','-Wall','-Wextra','-Werror',str(source),'-o',str(binary)],check=True)
 print(ref+':',flush=True);subprocess.run([str(binary)],check=True)
