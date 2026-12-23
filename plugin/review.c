#include <JudasEditorPlugin.h>
#include <stdio.h>
#include <stdlib.h>
#include "samples.h"

typedef struct { int task, tick, effort; } Review;
static void *create(void) { return calloc(1, sizeof(Review)); }

static int draw(void *instance, const JudasPanelUI *ui) {
    Review *r=instance;
    char line[120];
    ui->text("Offline review | frozen actions");
    for(int i=0;i<TASKS;i++)
        if(ui->button(names[i])) r->task=i;
    if(ui->button("Next 250 ms")) r->tick=(r->tick+5)%60;
    if(ui->button("Effort penalty x1 / x2")) r->effort=!r->effort;
    snprintf(line,sizeof line,"%s   %.2f s   penalty x%d",names[r->task],(r->tick+1)*.05,1+r->effort);
    ui->text(line);
    ui->text("                 Failed 0   Clone 20000");
    const double *a=rows[r->task][0][r->tick], *b=rows[r->task][1][r->tick];
    const char *labels[]={"Position m","Speed m/s","Action","Abs error"};
    for(int k=0;k<4;k++) {
        snprintf(line,sizeof line,"%-12s %8.3f   %8.3f",labels[k],a[k],b[k]);
        ui->text(line);
    }
    snprintf(line,sizeof line,"Reward       %8.3f   %8.3f",a[4]-r->effort*a[5],b[4]-r->effort*b[5]);
    ui->text(line);
    ui->text("Different seeds. Compare methods in report.");
    return 1;
}

const JudasEditorPlugin *judas_editor_plugin(void) {
    static const JudasEditorPlugin plugin={JUDAS_EDITOR_PLUGIN_ABI,sizeof(JudasEditorPlugin),
                                           "AI Studio | Review",create,draw,free};
    return &plugin;
}
