// Puntero virtual para pruebas: vp X Y [click|right|none]  (coordenadas absolutas 1920x1080)
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <wayland-client.h>
#include "vp-proto.h"

static struct zwlr_virtual_pointer_manager_v1 *mgr;
static struct wl_seat *seat;

static void reg(void *d, struct wl_registry *r, uint32_t name, const char *iface, uint32_t v) {
    if (!strcmp(iface, zwlr_virtual_pointer_manager_v1_interface.name))
        mgr = wl_registry_bind(r, name, &zwlr_virtual_pointer_manager_v1_interface, 1);
    else if (!strcmp(iface, wl_seat_interface.name))
        seat = wl_registry_bind(r, name, &wl_seat_interface, 1);
}
static void unreg(void *d, struct wl_registry *r, uint32_t n) {}
static const struct wl_registry_listener rl = { reg, unreg };

static uint32_t t(void) { static uint32_t ms = 1; return ms += 10; }

int main(int argc, char **argv) {
    if (argc < 2) return 2;
    struct wl_display *dpy = wl_display_connect(NULL);
    if (!dpy) { fprintf(stderr, "sin display\n"); return 1; }
    struct wl_registry *r = wl_display_get_registry(dpy);
    wl_registry_add_listener(r, &rl, NULL);
    wl_display_roundtrip(dpy);
    if (!mgr) { fprintf(stderr, "sin wlr-virtual-pointer\n"); return 1; }
    struct zwlr_virtual_pointer_v1 *p = zwlr_virtual_pointer_manager_v1_create_virtual_pointer(mgr, seat);
    if (!strcmp(argv[1], "-")) {   // secuencia por stdin: m X Y | c | r | s MS
        char op[8]; int a, b;
        while (scanf("%7s", op) == 1) {
            if (op[0] == 'm' && scanf("%d %d", &a, &b) == 2) {
                zwlr_virtual_pointer_v1_motion_absolute(p, t(), a, b, 1920, 1080);
                zwlr_virtual_pointer_v1_frame(p);
            } else if (op[0] == 'c' || op[0] == 'r') {
                uint32_t k = op[0] == 'r' ? 0x111 : 0x110;
                zwlr_virtual_pointer_v1_button(p, t(), k, WL_POINTER_BUTTON_STATE_PRESSED);
                zwlr_virtual_pointer_v1_frame(p); wl_display_roundtrip(dpy); usleep(60000);
                zwlr_virtual_pointer_v1_button(p, t(), k, WL_POINTER_BUTTON_STATE_RELEASED);
                zwlr_virtual_pointer_v1_frame(p);
            } else if (op[0] == 'd' || op[0] == 'u') {
                zwlr_virtual_pointer_v1_button(p, t(), 0x110, op[0] == 'd' ? WL_POINTER_BUTTON_STATE_PRESSED : WL_POINTER_BUTTON_STATE_RELEASED);
                zwlr_virtual_pointer_v1_frame(p);
            } else if (op[0] == 's' && scanf("%d", &a) == 1) {
                wl_display_roundtrip(dpy); usleep(a * 1000);
            } else if (op[0] == 'x') {       // ejecuta el resto de la línea en segundo plano
                char cmd[512]; if (fgets(cmd, sizeof cmd, stdin)) { char full[600]; cmd[strcspn(cmd, "\n")] = 0;
                    snprintf(full, sizeof full, "(%s) >/dev/null 2>&1 &", cmd); system(full); }
            } else if (op[0] == 'g') {       // captura con grim
                wl_display_roundtrip(dpy); char n[64]; if (scanf("%63s", n) == 1) {
                    char cmd[128]; snprintf(cmd, sizeof cmd, "grim /out/%s.png", n); system(cmd); }
            }
            wl_display_roundtrip(dpy);
        }
        return 0;
    }
    int x = atoi(argv[1]), y = atoi(argv[2]);
    zwlr_virtual_pointer_v1_motion_absolute(p, t(), x, y, 1920, 1080);
    zwlr_virtual_pointer_v1_frame(p);
    wl_display_roundtrip(dpy);
    const char *a = argc > 3 ? argv[3] : "none";
    uint32_t btn = !strcmp(a, "right") ? 0x111 : 0x110;
    if (strcmp(a, "none")) {
        usleep(150000);
        zwlr_virtual_pointer_v1_button(p, t(), btn, WL_POINTER_BUTTON_STATE_PRESSED);
        zwlr_virtual_pointer_v1_frame(p);
        wl_display_roundtrip(dpy);
        usleep(60000);
        zwlr_virtual_pointer_v1_button(p, t(), btn, WL_POINTER_BUTTON_STATE_RELEASED);
        zwlr_virtual_pointer_v1_frame(p);
        wl_display_roundtrip(dpy);
    }
    // Mantener el puntero vivo (si se destruye, sway lo quita y el hover se pierde)
    if (argc > 4) sleep(atoi(argv[4]));
    return 0;
}
