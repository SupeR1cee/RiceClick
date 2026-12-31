#define WIN32_LEAN_AND_MEAN
#define _WIN32_WINNT 0x0A00
#include <windows.h>
#include <shellapi.h>
#include <wchar.h>
typedef int (__cdecl *Entry)(int,wchar_t**);
static int error_box(void) {
    MessageBoxW(NULL,L"RiceClick could not start. Extract the full ZIP, then open RiceClick.exe.\n请先完整解压所有文件，再运行 RiceClick.exe。",L"RiceClick",MB_OK|MB_ICONERROR);
    return 1;
}
int WINAPI wWinMain(HINSTANCE h,HINSTANCE old,PWSTR raw,int show) {
    wchar_t root[32768],dll[32768],runtime[32768];
    DWORD len=GetModuleFileNameW(NULL,root,32768);
    if(!len||len>=32760) return error_box();
    wchar_t *end=wcsrchr(root,L'\\');
    if(!end)return error_box();
    *end=0;
    if(swprintf(runtime,32768,L"%ls\\runtime",root)<0 || swprintf(dll,32768,L"%ls\\python314.dll",runtime)<0)return error_box();
    if(!SetDefaultDllDirectories(LOAD_LIBRARY_SEARCH_SYSTEM32|LOAD_LIBRARY_SEARCH_USER_DIRS)||
       !AddDllDirectory(runtime)||!SetCurrentDirectoryW(root))return error_box();
    /* The Qt/Python extensions need the official x64 MSVC redistributable. */
    static const wchar_t *const vc[]={L"msvcp140.dll", L"msvcp140_1.dll", L"msvcp140_2.dll"};
    for(int i=0;i<3;i++){
        if(!LoadLibraryExW(vc[i],NULL,LOAD_LIBRARY_SEARCH_SYSTEM32)){
            MessageBoxW(NULL,
                L"RiceClick requires the Microsoft Visual C++ x64 Redistributable. Install or repair it from Microsoft, then try again.\n\n"
                L"请从微软官网下载或修复 Visual C++ x64 运行库，安装后再打开米粒右键。\n\n"
                L"https://learn.microsoft.com/cpp/windows/latest-supported-vc-redist",
                L"RiceClick",MB_OK|MB_ICONWARNING);
            return 1;
        }
    }
    HMODULE lib=LoadLibraryExW(dll,NULL,LOAD_LIBRARY_SEARCH_DLL_LOAD_DIR|LOAD_LIBRARY_SEARCH_DEFAULT_DIRS);
    if(!lib)return error_box();
    Entry run=(Entry)GetProcAddress(lib,"Py_Main");
    int argc=0;LPWSTR *input=CommandLineToArgvW(GetCommandLineW(),&argc);
    if(!run||!input||argc<1)return error_box();
    wchar_t **args=(wchar_t**)LocalAlloc(LPTR,(argc+7)*sizeof(wchar_t*));
    if(!args)return error_box();
    args[0]=input[0];args[1]=L"-I";args[2]=L"-B";args[3]=L"-X";args[4]=L"utf8";
    args[5]=L"-m";args[6]=L"rice_main";
    for(int i=1;i<argc;i++)args[i+6]=input[i];
    int rc=run(argc+6,args);
    LocalFree(args);LocalFree(input);
    return rc;
}
