#include <JudasEditorPlugin.h>
#include <assert.h>
#include <stdio.h>
#include <string.h>
static const char *click;
static int speed;
static char reward[100];
static int button(const char *label) { return strcmp(label,click)==0; }
static void text(const char *s) {
    if(strstr(s,"reverse (m/s)")) speed=1;
    if(strncmp(s,"Reward ",7)==0) snprintf(reward,sizeof reward,"%s",s);
}
int main(void) {
    const JudasEditorPlugin *p=judas_editor_plugin();
    void *instance=p->create();
    JudasPanelUI ui={text,button};
    click="reverse (m/s)";
    assert(p->draw(instance,&ui) && speed);
    char before[100];
    strcpy(before,reward);
    click="Effort penalty x1 / x2";
    assert(p->draw(instance,&ui) && strcmp(before,reward));
    puts(reward);
    click="Next 250 ms";
    for(int i=0;i<12;i++) assert(p->draw(instance,&ui));
    p->destroy(instance);
    return 0;
}
