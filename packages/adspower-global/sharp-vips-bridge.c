#define _GNU_SOURCE
#include <dlfcn.h>
#include <limits.h>
#include <pthread.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/*
 * Proxy library installed as libvips-cpp.so.<ver> with DT_NEEDED pointing to
 * the renamed upstream libvips-cpx.so.<ver>. It forwards the 6 GLib/GObject
 * symbols imported by prebuilt sharp-linux-x64.node (retargeted g_* -> v_*)
 * directly to sharp's bundled libvips-cpx.so.<ver>, preventing ELF symbol
 * interposition with newer host /lib64/libgobject-2.0.so.0 loaded globally by
 * Electron (which otherwise causes SIGSEGV in g_object_unref without breaking
 * Electron's PartitionAlloc allocator).
 */

#ifndef LIBVIPS_REAL_NAME
#error "LIBVIPS_REAL_NAME must be defined at compile time"
#endif

static pthread_once_t bridge_once = PTHREAD_ONCE_INIT;
static void *vips_handle = NULL;
static void (*p_g_free)(void *) = NULL;
static void *(*p_g_malloc)(size_t) = NULL;
static void *(*p_g_object_ref)(void *) = NULL;
static void (*p_g_object_unref)(void *) = NULL;
static unsigned int (*p_g_log_set_handler)(const char *, int, void *, void *) = NULL;
static unsigned long (*p_g_signal_connect_data)(void *, const char *, void *, void *, void *, int) = NULL;

static void *resolve_sym(const char *name) {
    void *sym = dlsym(vips_handle, name);
    if (!sym) {
        fprintf(stderr, "sharp-vips-bridge: failed to resolve %s from %s: %s\n",
                name, LIBVIPS_REAL_NAME, dlerror());
        abort();
    }
    return sym;
}

static void init_bridge_impl(void) {
    char sibling_path[PATH_MAX];
    const char *target = LIBVIPS_REAL_NAME;
    Dl_info info;
    if (dladdr((const void *)init_bridge_impl, &info) && info.dli_fname) {
        const char *slash = strrchr(info.dli_fname, '/');
        if (slash) {
            size_t dir_len = (size_t)(slash - info.dli_fname);
            if (dir_len + 1 + strlen(LIBVIPS_REAL_NAME) + 1 < sizeof(sibling_path)) {
                memcpy(sibling_path, info.dli_fname, dir_len);
                sibling_path[dir_len] = '/';
                strcpy(sibling_path + dir_len + 1, LIBVIPS_REAL_NAME);
                target = sibling_path;
            }
        }
    }

    vips_handle = dlopen(target, RTLD_LAZY | RTLD_LOCAL | RTLD_NOLOAD);
    if (!vips_handle) {
        vips_handle = dlopen(target, RTLD_LAZY | RTLD_LOCAL);
    }
    if (!vips_handle) {
        fprintf(stderr, "sharp-vips-bridge: dlopen(%s) failed: %s\n",
                target, dlerror());
        abort();
    }
    p_g_free = (void (*)(void *))resolve_sym("g_free");
    p_g_malloc = (void *(*)(size_t))resolve_sym("g_malloc");
    p_g_object_ref = (void *(*)(void *))resolve_sym("g_object_ref");
    p_g_object_unref = (void (*)(void *))resolve_sym("g_object_unref");
    p_g_log_set_handler = (unsigned int (*)(const char *, int, void *, void *))resolve_sym("g_log_set_handler");
    p_g_signal_connect_data = (unsigned long (*)(void *, const char *, void *, void *, void *, int))resolve_sym("g_signal_connect_data");
}

static inline void ensure_bridge(void) {
    pthread_once(&bridge_once, init_bridge_impl);
}

void v_free(void *mem) {
    ensure_bridge();
    p_g_free(mem);
}

void *v_malloc(size_t n_bytes) {
    ensure_bridge();
    return p_g_malloc(n_bytes);
}

void *v_object_ref(void *obj) {
    ensure_bridge();
    return p_g_object_ref(obj);
}

void v_object_unref(void *obj) {
    ensure_bridge();
    p_g_object_unref(obj);
}

unsigned int v_log_set_handler(const char *domain, int levels, void *func, void *data) {
    ensure_bridge();
    return p_g_log_set_handler(domain, levels, func, data);
}

unsigned long v_signal_connect_data(void *inst, const char *sig, void *handler, void *data, void *destroy, int flags) {
    ensure_bridge();
    return p_g_signal_connect_data(inst, sig, handler, data, destroy, flags);
}
