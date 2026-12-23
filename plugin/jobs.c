#include <JudasEditorPlugin.h>
#include <stdio.h>
#include <stdlib.h>

static void *create(void) { return calloc(1, 1); }

static int draw(void *instance, const JudasPanelUI *panel) {
    (void)instance;
    const JudasProcessUI *ui = (const JudasProcessUI *)panel;
    static const char *const status[] = {"Ready", "Running", "Saving before pause",
        "Paused and saved", "Saving before cancel", "Cancelled", "Complete", "Stopped"};
    if (!ui->available) {
        panel->text("Use the worker launcher in Edit mode.");
        return 1;
    }
    if (ui->state >= sizeof status / sizeof status[0])
        return 0;
    char text[96];
    snprintf(text, sizeof text, "Lane control   /   %s", status[ui->state]);
    panel->text(text);
    if (ui->total) {
        const char *stage = ui->completed <= 1920 ? "Search" :
                            ui->completed <= 2070 ? "Validation" : "Holdout";
        snprintf(text, sizeof text, "%s   %u / %u", stage, ui->completed, ui->total);
        panel->text(text);
        snprintf(text, sizeof text, "%s %.4f",
                 ui->state == JUDAS_JOB_DONE ? "Selected mean" : "Last return", ui->metric);
        panel->text(text);
    }
    if (*ui->error)
        panel->text(ui->error);
    if (ui->state == JUDAS_JOB_RUNNING || ui->state == JUDAS_JOB_PAUSED) {
        if (ui->state == JUDAS_JOB_RUNNING && panel->button("Pause job"))
            *ui->action = JUDAS_JOB_PAUSE;
        else if (ui->state == JUDAS_JOB_PAUSED && panel->button("Resume job"))
            *ui->action = JUDAS_JOB_RESUME;
        else if (panel->button("Cancel job"))
            *ui->action = JUDAS_JOB_CANCEL;
    } else if (ui->state == JUDAS_JOB_IDLE || ui->state == JUDAS_JOB_FAILED ||
               ui->state == JUDAS_JOB_CANCELLED) {
        if (panel->button("Start job"))
            *ui->action = JUDAS_JOB_START;
        else if (panel->button("Restore job"))
            *ui->action = JUDAS_JOB_RESTORE;
        panel->text("Start requires a fresh run name.");
    }
    return 1;
}

const JudasEditorPlugin *judas_editor_plugin(void) {
    static const JudasEditorPlugin d = {JUDAS_EDITOR_PROCESS_ABI, sizeof d, "AI Studio | Lane", create, draw, free};
    return &d;
}
