/* Test on a fresh Windows runner, with a synthetic PNG and our own per-user
   registration. Capture only the menu created by this test and the matching
   RiceClick application popup, never the desktop. */
#define COBJMACROS
#ifndef UNICODE
#define UNICODE
#endif
#define _UNICODE
#include <windows.h>
#include <shlobj.h>
#include <stdio.h>
#include <stdlib.h>
#include <wchar.h>
static int captured = 0;
static const wchar_t *outfile;
static BOOL snapshot(HWND);
static BOOL CALLBACK check_popup(HWND wnd, LPARAM unused) {
    wchar_t name[64]; DWORD pid = 0;
    if (GetWindowThreadProcessId(wnd,&pid)!=GetCurrentThreadId() || pid!=GetCurrentProcessId())return TRUE;
    if (!GetClassNameW(wnd,name,64) || wcscmp(name,L"#32768") || !IsWindowVisible(wnd))return TRUE;
    return snapshot(wnd);
}
static BOOL snapshot(HWND wnd) {
    RECT rect;
    if(!GetWindowRect(wnd,&rect))return TRUE;
    int width=rect.right-rect.left,height=rect.bottom-rect.top;
    if(width<80 || height<50 || width>1800 || height>2300)return TRUE;
    HDC screen=GetDC(wnd),mem=CreateCompatibleDC(screen);
    BITMAPINFO bi={0};bi.bmiHeader.biSize=sizeof(BITMAPINFOHEADER);
    bi.bmiHeader.biWidth=width;bi.bmiHeader.biHeight=height;
    bi.bmiHeader.biPlanes=1;bi.bmiHeader.biBitCount=32;
    void *data=NULL;
    HBITMAP bmp=CreateDIBSection(mem,&bi,DIB_RGB_COLORS,&data,NULL,0);
    if(bmp && data) {
        HGDIOBJ old=SelectObject(mem,bmp);
        if(PrintWindow(wnd,mem,2)) {
            GdiFlush();
            unsigned long *pixels=(unsigned long*)data;
            int diff=0;
            for(int i=0;i<width*height;i++)if((pixels[i]&0xffffff)!=(pixels[0]&0xffffff))diff++;
            if(diff>width*2){
                FILE *f=_wfopen(outfile,L"wb");
                if(f){
                    BITMAPFILEHEADER h={0};
                    h.bfType=0x4d42;h.bfOffBits=sizeof(h)+sizeof(BITMAPINFOHEADER);
                    h.bfSize=h.bfOffBits+width*height*4;
                    fwrite(&h,sizeof(h),1,f);fwrite(&bi.bmiHeader,sizeof(BITMAPINFOHEADER),1,f);
                    fwrite(data,4,width*height,f);fclose(f);
                    captured=1;
                }
            }
        }
        SelectObject(mem,old);DeleteObject(bmp);
    }
    DeleteDC(mem);ReleaseDC(wnd,screen);
    return !captured;
}
static VOID CALLBACK end_preview(HWND hwnd,UINT msg,UINT_PTR id,DWORD now) {
    KillTimer(NULL,id);
    EnumThreadWindows(GetCurrentThreadId(),check_popup,0);
    EndMenu();
}
static const wchar_t *app_path;
static HWND rice_popup;
static BOOL CALLBACK find_rice(HWND wnd, LPARAM unused) {
    if(!IsWindowVisible(wnd))return TRUE;
    DWORD pid=0;
    GetWindowThreadProcessId(wnd,&pid);
    if(!pid||pid==GetCurrentProcessId())return TRUE;
    HANDLE p=OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION,FALSE,pid);
    if(!p)return TRUE;
    wchar_t exe[32768];
    DWORD length=32768;
    BOOL same=QueryFullProcessImageNameW(p,0,exe,&length)&&_wcsicmp(exe,app_path)==0;
    CloseHandle(p);
    if(!same)return TRUE;
    wchar_t title[250]={0};
    if(GetWindowTextW(wnd,title,250)>0 && !wcsncmp(title,L"RiceClick",9) && wcsstr(title,L"PNG")){
        rice_popup=wnd;
        return FALSE;
    }
    return TRUE;
}
static int launch_and_check(IContextMenu *context,HWND owner,UINT id,const wchar_t *second) {
    if(id<1||id>0x6fff)return 10;
    CMINVOKECOMMANDINFO cmd={0};
    cmd.cbSize=sizeof(cmd);
    cmd.hwnd=owner;
    cmd.fMask=CMIC_MASK_NOASYNC;
    cmd.lpVerb=MAKEINTRESOURCEA(id-1);
    cmd.nShow=SW_SHOWNORMAL;
    HRESULT hr=IContextMenu_InvokeCommand(context,&cmd);
    printf("RiceClick command returned %08lx\n",(unsigned long)hr);
    if(FAILED(hr))return 11;
    for(int i=0;i<200&&!rice_popup;++i){
        MSG msg;
        while(PeekMessageW(&msg,NULL,0,0,PM_REMOVE)){
            TranslateMessage(&msg);DispatchMessageW(&msg);
        }
        EnumWindows(find_rice,0);
        Sleep(100);
    }
    if(!rice_popup)return 12;
    Sleep(400);
    if(!IsWindowVisible(rice_popup))return 13;
    outfile=second;
    captured=0;
    snapshot(rice_popup);
    printf("PASS Windows Shell invoked RiceClick.exe and received the PNG selection. Popup image: %d\n",captured);
    PostMessageW(rice_popup,WM_CLOSE,0,0);
    for(int i=0;i<50&&IsWindowVisible(rice_popup);++i)Sleep(100);
    return IsWindowVisible(rice_popup)?14:0;
}
int wmain(int argc,wchar_t **argv) {
    if(argc!=5 || !_wgetenv(L"GITHUB_ACTIONS") || wcscmp(_wgetenv(L"GITHUB_ACTIONS"),L"true"))return 2;
    app_path=argv[3];
    outfile=argv[2];
    if(FAILED(OleInitialize(NULL)))return 3;
    PIDLIST_ABSOLUTE full=NULL; PCUITEMID_CHILD child=NULL;
    IShellFolder *folder=NULL; IContextMenu *context=NULL;
    if(FAILED(SHParseDisplayName(argv[1],NULL,&full,0,NULL)))return 4;
    if(FAILED(SHBindToParent(full,&IID_IShellFolder,(void**)&folder,&child)))return 5;
    HWND owner=CreateWindowExW(0,L"STATIC",L"RiceClick menu test",WS_POPUP,0,0,1,1,NULL,NULL,NULL,NULL);
    if(!owner)return 6;
    if(FAILED(IShellFolder_GetUIObjectOf(folder,owner,1,&child,&IID_IContextMenu,NULL,(void**)&context)))return 7;
    HMENU pop=CreatePopupMenu();
    if(FAILED(IContextMenu_QueryContextMenu(context,pop,0,1,0x6fff,CMF_NORMAL)))return 8;
    int count=GetMenuItemCount(pop),found=-1;
    for(int i=0;i<count;i++){
        wchar_t title[300]={0};GetMenuStringW(pop,i,title,300,MF_BYPOSITION);
        if(!wcscmp(title,L"RiceClick 米粒右键"))found=i;
    }
    printf("IContextMenu: %d items, RiceClick index %d\n",count,found);
    if(found>=0 && SetTimer(NULL,0,480,end_preview)){
        TrackPopupMenuEx(pop,TPM_NONOTIFY|TPM_RETURNCMD|TPM_LEFTALIGN,60,40,owner,NULL);
    }
    printf("Menu image saved: %d\n",captured);
    int result=found<0?9:launch_and_check(context,owner,GetMenuItemID(pop,found),argv[4]);
    DestroyMenu(pop);DestroyWindow(owner);
    IContextMenu_Release(context);IShellFolder_Release(folder);CoTaskMemFree(full);OleUninitialize();
    return result;
}
