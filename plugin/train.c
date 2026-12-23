#define _POSIX_C_SOURCE 200809L
#include <JudasEditorPlugin.h>
#include <stdio.h>
#include <stdlib.h>
#include <fcntl.h>
#include <unistd.h>
#include <string.h>

typedef struct {
    int dir, values[5], page, forked, saved, error;
} Config;

static void *create(void) {
    const char *dir=getenv("STUDIO_TASK_DIR");
    if (!dir || *dir!='/') return NULL;
    Config *c=calloc(1,sizeof *c);
    if (!c) return NULL;
    c->dir=open(dir,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);
    if (c->dir<0) { free(c); return NULL; }
    c->values[0]=1;
    c->values[3]=1;
    const char *parent=getenv("STUDIO_PARENT_MODE");
    if(parent) { c->forked=1; c->values[0]=*parent=='1'; }
    int fd=openat(c->dir,"settings",O_RDONLY|O_NOFOLLOW|O_NONBLOCK|O_CLOEXEC);
    if (fd>=0) {
        char buf[11]={0};
        c->saved=1;
        if (read(fd,buf,sizeof buf)!=10) c->error=1;
        for(int i=0;i<5;i++) {
            if (buf[i*2]!='0' && buf[i*2]!='1') c->error=1;
            else c->values[i]=buf[i*2]-'0';
        }
        close(fd);
    }
    return c;
}
static void destroy(void *instance) {
    Config *c=instance;
    close(c->dir);
    free(c);
}
static int persist(Config *c) {
    int fd=openat(c->dir,"settings",O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC,0600);
    if(fd<0) return 0;
    int *v=c->values;
    int ok=dprintf(fd,"%d %d %d %d %d\n",v[0],v[1],v[2],v[3],v[4])==10 && fsync(fd)==0;
    close(fd);
    return ok && fsync(c->dir)==0;
}
static int draw(void *instance,const JudasPanelUI *panel) {
    Config *c=instance;
    int *v=c->values;
    const JudasProcessUI *ui=(const JudasProcessUI *)panel;
    if (!ui->available) { panel->text("Open via train.py in Edit mode."); return 1; }
    if (c->error) { panel->text("Invalid settings. Choose a fresh run ID."); return 1; }
    static const char *labels[5][2]={
        {"Position (m)","Reverse speed (m/s)"},{"Range 2 m","Range 3 m"},
        {"Effort 0.01","Effort 0.10"},{"Fixed difficulty","Easy first half"},
        {"From imitation","From scratch"}};
    for(int i=0;i<5;i++) {
        if(c->forked && i==4) panel->text("From forked checkpoint");
        else if(c->saved || (c->forked && !i)) panel->text(labels[i][v[i]]);
        else if(panel->button(labels[i][v[i]])) v[i]^=1;
    }
    char line[120];
    snprintf(line,sizeof line,"Reward at error 1, speed 0, full input: %.2f",v[2]?-1.1:-1.01);
    panel->text(line);
    static const char *names[]={"Ready","Training","Pausing","Paused","Stopping","Cancelled","Complete","Stopped"};
    if(ui->state>JUDAS_JOB_FAILED) return 0;
    snprintf(line,sizeof line,"%s   %u / 13 checkpoints",names[ui->state],ui->completed);
    panel->text(line);
    if (*ui->error) panel->text(ui->error);
    if(!c->saved && ui->state==JUDAS_JOB_IDLE && panel->button("Start job")) {
        if(persist(c)) { c->saved=1; *ui->action=JUDAS_JOB_START; }
        else c->error=1;
    } else if(ui->state==JUDAS_JOB_RUNNING || ui->state==JUDAS_JOB_PAUSED) {
        if(ui->state==JUDAS_JOB_RUNNING && panel->button("Pause job")) *ui->action=JUDAS_JOB_PAUSE;
        if(ui->state==JUDAS_JOB_PAUSED && panel->button("Resume job")) *ui->action=JUDAS_JOB_RESUME;
        if(panel->button("Cancel job")) *ui->action=JUDAS_JOB_CANCEL;
    } else if(c->saved && ui->state!=JUDAS_JOB_DONE && panel->button("Restore job"))
        *ui->action=JUDAS_JOB_RESTORE;
    if(c->saved) {
        int fd=openat(c->dir,"scores",O_RDONLY|O_NOFOLLOW|O_NONBLOCK|O_CLOEXEC);
        if(fd<0) return 1;
        FILE *fp=fdopen(fd,"r");
        if(!fp) { close(fd); return 1; }
        double errors[13],scores[13];
        int n=0,exits[13];
        while(n<13 && fscanf(fp,"%lf%d%lf",&errors[n],&exits[n],&scores[n])==3) n++;
        fclose(fp);
        if(!n) return 1;
        if(panel->button("Browse checkpoints")) c->page=(c->page+1)%n;
        int i=(n-1-c->page%n);
        snprintf(line,sizeof line,"#%d   error %.4f   exits %d   return %.4f",i,errors[i],exits[i],scores[i]);
        panel->text(line);
        int best=0;
        for(int k=1;k<n;k++)
            if(exits[k]<exits[best] || (exits[k]==exits[best] && scores[k]>scores[best])) best=k;
        snprintf(line,sizeof line,"Validation leader #%d   error %.4f",best,errors[best]);
        panel->text(line);
        panel->text("Tune with --fork run-id:number");
    }
    return 1;
}
const JudasEditorPlugin *judas_editor_plugin(void) {
    static const JudasEditorPlugin d={JUDAS_EDITOR_PROCESS_ABI,sizeof d,"AI Studio | Train",create,draw,destroy};
    return &d;
}
