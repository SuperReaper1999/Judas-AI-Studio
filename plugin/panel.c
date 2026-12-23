#define _POSIX_C_SOURCE 200809L
#include <JudasEditorPlugin.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

static const JudasDropRequest presets[] = {
    {JUDAS_DROP_START, 480, 2.0f},
    {JUDAS_DROP_START, 240, 5.0f}
};

typedef struct {
    float height, speed;
    double elapsed;
    int valid;
} Result;

typedef struct {
    Result results[2];
    int selected, pending, previous, summary;
    double started;
} Studio;

static double now(void) {
    struct timespec ts;
    if (clock_gettime(CLOCK_MONOTONIC, &ts) != 0)
        return -1;
    return ts.tv_sec + ts.tv_nsec * 1e-9;
}

static void *create(void) {
    return calloc(1, sizeof(Studio));
}

static void compare(const Studio *s, const JudasPanelUI *panel) {
    char line[96];
    panel->text("      End m   Peak m/s   Wall ms");
    for (int i = 0; i < 2; ++i) {
        const Result *r = &s->results[i];
        if (r->valid && r->elapsed < 0)
            snprintf(line, sizeof line, "%c    %.3f     %.3f       n/a", 'A' + i, r->height, r->speed);
        else if (r->valid)
            snprintf(line, sizeof line, "%c    %.3f     %.3f       %.1f", 'A' + i,
                     r->height, r->speed, r->elapsed * 1000);
        else
            snprintf(line, sizeof line, "%c    No completed run", 'A' + i);
        panel->text(line);
    }
    if (s->results[0].valid && s->results[1].valid) {
        snprintf(line, sizeof line, "Peak B - A   %+.3f m/s", s->results[1].speed - s->results[0].speed);
        panel->text(line);
    }
}

static int draw(void *instance, const JudasPanelUI *panel) {
    Studio *s = instance;
    const JudasSimulationUI *ui = (const JudasSimulationUI *)panel;
    char line[96];
    panel->text("Sphere drop   /   120 Hz");
    if (!ui->available) {
        *s = (Studio){0};
        panel->text("Open a project in Edit mode.");
        return 1;
    }
    if (ui->state == JUDAS_DROP_IDLE && s->previous != JUDAS_DROP_IDLE)
        *s = (Studio){0};
    s->previous = ui->state;
    if (ui->error && *ui->error)
        panel->text(ui->error);
    if (ui->state == JUDAS_DROP_RUNNING) {
        snprintf(line, sizeof line, "%c   %u / %u steps", 'A' + s->selected,
                 ui->completed_steps, ui->total_steps);
        panel->text(line);
        if (panel->button("Cancel drop"))
            ui->request->action = JUDAS_DROP_CANCEL;
    } else {
        if (s->pending && ui->state == JUDAS_DROP_COMPLETE &&
            ui->completed_steps == presets[s->selected].steps) {
            double end = now();
            s->results[s->selected] = (Result){ui->final_height, ui->peak_downward_speed,
                s->started >= 0 && end >= s->started ? end - s->started : -1, 1};
        }
        if (s->pending && ui->state == JUDAS_DROP_COMPLETE)
            s->summary = 1;
        s->pending = 0;
        if (ui->state == JUDAS_DROP_CANCELLED)
            panel->text("Cancelled");
        if (ui->state == JUDAS_DROP_FAILED)
            panel->text("Drop failed");
        if (s->summary) {
            compare(s, panel);
            if (panel->button("Back to presets"))
                s->summary = 0;
            return 1;
        }
        if (panel->button("A   2 m / 4 s"))
            s->selected = 0;
        if (panel->button("B   5 m / 2 s"))
            s->selected = 1;
        panel->text(s->selected ? "Selected B" : "Selected A");
        if (panel->button("Run drop")) {
            *ui->request = presets[s->selected];
            s->pending = 1;
            s->started = now();
        }
    }
    if (!s->pending && (s->results[0].valid || s->results[1].valid) && panel->button("Compare results"))
        s->summary = 1;
    return 1;
}

const JudasEditorPlugin *judas_editor_plugin(void) {
    static const JudasEditorPlugin descriptor = {
        JUDAS_EDITOR_SIMULATION_ABI, sizeof(JudasEditorPlugin), "AI Studio", create, draw, free
    };
    return &descriptor;
}
