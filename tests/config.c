#include <JudasEditorPlugin.h>
#include <string.h>
#include <assert.h>

static const char *click;
static void text(const char *s) { (void)s; }
static int button(const char *s) { return strcmp(click,s)==0; }

int main(int argc,char **argv) {
    assert(argc==2);
    const JudasEditorPlugin *p=judas_editor_plugin();
    void *instance=p->create();
    uint32_t action=0;
    JudasProcessUI ui={{text,button},1,JUDAS_JOB_IDLE,0,0,0,"",&action};
    assert(instance);
    const char *steps[]={"Reverse speed (m/s)","Range 2 m","Effort 0.01","Start job"};
    for(int i=0;i<4;i++) {
        click=steps[i];
        assert(p->draw(instance,&ui.panel));
    }
    assert(action==JUDAS_JOB_START);
    p->destroy(instance);
    (void)argv;
    return 0;
}
