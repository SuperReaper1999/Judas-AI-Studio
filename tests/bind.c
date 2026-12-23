#include <assert.h>
#include <string.h>
#include <JudasEditorPlugin.h>
static const char *click;
static int button(const char *name) { return strncmp(name,click,strlen(click))==0; }
static void text(const char *s) { (void)s; }
int main(int argc,char **argv) {
    const JudasEditorPlugin *p=judas_editor_plugin();
    void *b=p->create();
    JudasPanelUI ui={text,button};
    for(int i=1;i<argc;i++) {
        click=argv[i];
        assert(p->draw(b,&ui));
    }
    p->destroy(b);
    return 0;
}
