#define _POSIX_C_SOURCE 200809L
#include <JudasEditorPlugin.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include "catalog.h"

typedef struct { int model, channel[2], gain[2], force, saved; } Binding;

static void *create(void) {
    Binding *b=calloc(1,sizeof *b);
    if(b) b->channel[1]=1;
    return b;
}

static int draw(void *instance,const JudasPanelUI *ui) {
    Binding *b=instance;
    char label[120];
    if(ui->button("Change task") && !b->saved) {
        b->model=(b->model+1)%MODEL_COUNT;
        b->channel[0]=0;
        b->channel[1]=1;
    }
    const Catalog *m=&catalog[b->model];
    ui->text(m->name);
    for(int i=0;i<2;i++) {
        snprintf(label,sizeof label,"Input %d   %s",i+1,m->channels[b->channel[i]]);
        if(ui->button(label) && !b->saved) {
            do { b->channel[i]=(b->channel[i]+1)%m->count; }
            while(b->channel[i]==b->channel[1-i]);
        }
        snprintf(label,sizeof label,"Scale %d   x%.2f",i+1,scales[b->gain[i]]);
        if(ui->button(label) && !b->saved) b->gain[i]=(b->gain[i]+1)%3;
    }
    snprintf(label,sizeof label,"%s   %.2f %s",m->output,m->limit*(b->force?.75:1),m->unit);
    if(ui->button(label) && !b->saved) b->force^=1;
    if(b->saved) ui->text(b->saved==1?"Saved. Close editor to continue.":"Could not save. Use a fresh run.");
    else if(ui->button("Save bindings")) {
        const char *dir=getenv("STUDIO_BINDINGS_DIR");
        int d=dir && *dir=='/' ? open(dir,O_DIRECTORY|O_RDONLY|O_NOFOLLOW|O_CLOEXEC) : -1;
        int fd=d<0?-1:openat(d,"selection",O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC,0600);
        b->saved=-1;
        if(fd>=0) {
            if(dprintf(fd,"%s %d %d %d %d %d %d\n",fingerprint,b->model,b->channel[0],
                     b->channel[1],b->gain[0],b->gain[1],b->force)>0 && !fsync(fd) && !fsync(d))
                b->saved=1;
            close(fd);
        }
        if(d>=0) close(d);
    }
    return 1;
}

const JudasEditorPlugin *judas_editor_plugin(void) {
    static const JudasEditorPlugin d={JUDAS_EDITOR_PLUGIN_ABI,sizeof d,"Studio | Bindings",create,draw,free};
    return &d;
}
