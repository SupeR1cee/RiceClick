// RiceClick's isolated Python entry point. No shell, user-site or -c evaluation.
#include <Python.h>
#include <mach-o/dyld.h>
#include <unistd.h>
#include <stdlib.h>
#include <stdio.h>
#include <libgen.h>
#include <limits.h>
#include <locale.h>

static void check(PyStatus status) {
    if (PyStatus_Exception(status)) Py_ExitStatusException(status);
}
static void append(PyConfig *config, const char *base, const char *suffix) {
    char path[PATH_MAX];
    if (snprintf(path, sizeof path, "%s/%s",base,suffix) >= sizeof path) exit(70);
    wchar_t *wide = Py_DecodeLocale(path, NULL);
    if (!wide) exit(70);
    check(PyWideStringList_Append(&config->module_search_paths, wide));
    PyMem_RawFree(wide);
}
int main(void) {
    char buf[PATH_MAX], exe[PATH_MAX], root[PATH_MAX], script[PATH_MAX];
    uint32_t n = sizeof buf;
    if (_NSGetExecutablePath(buf, &n) != 0 || !realpath(buf,exe)) return 70;
    snprintf(buf, sizeof buf, "%s",exe);
    char *dir=dirname(buf);
    if (snprintf(root,sizeof root,"%s/..",dir) >= sizeof root ||
        snprintf(script,sizeof script,"%s/Resources/engine.py",root)>=sizeof script) return 70;
    if (chdir("/") != 0) return 70;
    setlocale(LC_CTYPE,"");
    PyPreConfig pre;
    PyPreConfig_InitIsolatedConfig(&pre); pre.utf8_mode=1;
    check(Py_PreInitialize(&pre));
    PyConfig conf;
    PyConfig_InitIsolatedConfig(&conf);
    conf.site_import = 0; conf.write_bytecode = 0;
    conf.parse_argv = 0; conf.optimization_level = 0;
    conf.module_search_paths_set=1;
    check(PyConfig_SetBytesString(&conf,&conf.program_name,exe));
    check(PyConfig_SetBytesString(&conf,&conf.home,root));
    check(PyConfig_SetBytesString(&conf,&conf.run_filename,script));
    append(&conf,root,"Resources/stdlib");
    append(&conf,root,"Frameworks");
    append(&conf,root,"Resources/vendor");
    append(&conf,root,"Resources");
    check(Py_InitializeFromConfig(&conf));
    PyConfig_Clear(&conf);
    return Py_RunMain();
}
