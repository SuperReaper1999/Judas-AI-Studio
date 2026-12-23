// Test-only button driver. Stock Drop automation expects a final 480-step
// result. Run B first, read its actual result, then request A on that draw.
#include <JudasEditorPlugin.h>
#include <stdio.h>
#include <string.h>

const JudasEditorPlugin *studio_descriptor(void);
static const JudasPanelUI *buttons;
static int phase;
static void *create(void) {
    phase = 0;
    return studio_descriptor()->create();
}
static int button(const char *label) {
    if (phase == 0 && !strcmp(label, "B   5 m / 2 s")) {
        buttons->button(label);
        return 1;
    }
    return buttons->button(label);
}
static void record(const char *line) {
    fprintf(stderr, "Studio view %s\n", line);
}
static int next(const char *label) {
    return !strcmp(label, "Back to presets") || !strcmp(label, "A   2 m / 4 s") ||
           !strcmp(label, "Run drop");
}
static int draw(void *p, const JudasPanelUI *panel) {
    JudasSimulationUI copy = *(const JudasSimulationUI *)panel;
    const JudasEditorPlugin *studio = studio_descriptor();
    if (phase == 0 && copy.state == JUDAS_DROP_COMPLETE) {
        fprintf(stderr, "Studio B result %u %.6f %.6f\n", copy.completed_steps,
                copy.final_height, copy.peak_downward_speed);
        copy.panel = (JudasPanelUI){record, next};
        if (!studio->draw(p, &copy.panel) || !studio->draw(p, &copy.panel))
            return 0;
        phase = 1;
        fprintf(stderr, "Studio A requested after B\n");
        return 1;
    }
    buttons = panel;
    copy.panel.button = button;
    int ok = studio->draw(p, &copy.panel);
    buttons = NULL;
    return ok;
}
static void destroy(void *p) {
    studio_descriptor()->destroy(p);
}
const JudasEditorPlugin *judas_editor_plugin(void) {
    static const JudasEditorPlugin d = {JUDAS_EDITOR_SIMULATION_ABI, sizeof d, "AI Studio", create, draw, destroy};
    return &d;
}
