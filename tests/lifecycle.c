// Synthetic views test the actual shared library. No physics claims here.
#include <JudasEditorPlugin.h>
#include <assert.h>
#include <dlfcn.h>
#include <stdio.h>
#include <string.h>

static const char *click;
static int selected_a, compared;

static void line(const char *s) {
    if (!strcmp(s, "Selected A"))
        selected_a = 1;
    if (strstr(s, "Peak B - A   +3.796"))
        compared = 1;
}

static int button(const char *s) {
    return click && !strcmp(click, s);
}

static JudasDropRequest frame(const JudasEditorPlugin *d, void *p, unsigned state,
                              const char *label, unsigned steps, float peak) {
    JudasDropRequest request = {0};
    JudasSimulationUI v = {{line, button}, 1, state, steps, steps, .25f, peak, "", &request};
    click = label;
    assert(d->draw(p, &v.panel));
    return request;
}

int main(int argc, char **argv) {
    assert(argc == 2);
    for (int i = 0; i < 3; i++) {
        void *handle = dlopen(argv[1], RTLD_NOW | RTLD_LOCAL);
        assert(handle);
        const JudasEditorPlugin *(*query)(void) = dlsym(handle, "judas_editor_plugin");
        assert(query);
        const JudasEditorPlugin *d = query();
        assert(d->abi == JUDAS_EDITOR_SIMULATION_ABI && d->size == sizeof *d);
        void *p = d->create();
        assert(p);
        selected_a = compared = 0;
        JudasDropRequest a = frame(d,p,JUDAS_DROP_IDLE,"Run drop",0,0);
        assert(selected_a && a.action == JUDAS_DROP_START && a.height == 2 && a.steps == 480);
        frame(d,p,JUDAS_DROP_RUNNING,NULL,32,0);
        frame(d,p,JUDAS_DROP_COMPLETE,"Back to presets",480,5.804f);
        frame(d,p,JUDAS_DROP_COMPLETE,"B   5 m / 2 s",480,5.804f);
        JudasDropRequest b = frame(d,p,JUDAS_DROP_COMPLETE,"Run drop",480,5.804f);
        assert(b.action == JUDAS_DROP_START && b.height == 5 && b.steps == 240);
        frame(d,p,JUDAS_DROP_RUNNING,NULL,32,0);
        frame(d,p,JUDAS_DROP_COMPLETE,"Back to presets",240,9.6f);
        assert(compared);
        frame(d,p,JUDAS_DROP_COMPLETE,"Run drop",240,9.6f);
        assert(frame(d,p,JUDAS_DROP_RUNNING,"Cancel drop",96,0).action == JUDAS_DROP_CANCEL);
        compared = 0;
        frame(d,p,JUDAS_DROP_CANCELLED,"Compare results",96,0);
        frame(d,p,JUDAS_DROP_CANCELLED,"Back to presets",96,0);
        assert(compared);
        frame(d,p,JUDAS_DROP_CANCELLED,"Run drop",96,0);
        frame(d,p,JUDAS_DROP_RUNNING,NULL,16,0);
        d->destroy(p);
        assert(dlclose(handle) == 0);
    }
    puts("Three load, compare, cancel, repeat and active teardown cycles passed");
}
