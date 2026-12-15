#include "cn2_nanocore.h"

#include <stdlib.h>

struct cn2_supervisor {
    int64_t            idle_timeout_ms;
    int64_t            last_active_ms;
    cn2_worker_state_t state;
};

cn2_status_t cn2_supervisor_create(int64_t idle_timeout_ms, cn2_supervisor_t **out) {
    if (out == NULL || idle_timeout_ms < 0) {
        return CN2_ERR_INVALID_ARG;
    }
    cn2_supervisor_t *sup = (cn2_supervisor_t *)calloc(1, sizeof(cn2_supervisor_t));
    if (sup == NULL) {
        return CN2_ERR_OOM_CEILING;
    }
    sup->idle_timeout_ms = idle_timeout_ms;
    sup->last_active_ms = 0;
    sup->state = CN2_STATE_HIBERNATING;
    *out = sup;
    return CN2_OK;
}

void cn2_supervisor_destroy(cn2_supervisor_t *sup) {
    free(sup);
}

cn2_status_t cn2_supervisor_wake(cn2_supervisor_t *sup, int64_t now_ms) {
    if (sup == NULL || now_ms < 0) {
        return CN2_ERR_INVALID_ARG;
    }
    sup->state = CN2_STATE_ACTIVE;
    sup->last_active_ms = now_ms;
    return CN2_OK;
}

cn2_status_t cn2_supervisor_touch(cn2_supervisor_t *sup, int64_t now_ms) {
    if (sup == NULL || now_ms < 0) {
        return CN2_ERR_INVALID_ARG;
    }
    if (sup->state == CN2_STATE_ACTIVE) {
        sup->last_active_ms = now_ms;
    }
    return CN2_OK;
}

cn2_status_t cn2_supervisor_reap_idle(cn2_supervisor_t *sup, int64_t now_ms, int32_t *did_hibernate) {
    if (sup == NULL || now_ms < 0 || did_hibernate == NULL) {
        return CN2_ERR_INVALID_ARG;
    }
    *did_hibernate = 0;
    if (sup->state == CN2_STATE_ACTIVE) {
        int64_t elapsed = now_ms - sup->last_active_ms;
        if (elapsed >= sup->idle_timeout_ms) {
            sup->state = CN2_STATE_HIBERNATING;
            *did_hibernate = 1;
        }
    }
    return CN2_OK;
}

cn2_worker_state_t cn2_supervisor_state(const cn2_supervisor_t *sup) {
    if (sup == NULL) {
        return CN2_STATE_HIBERNATING;
    }
    return sup->state;
}
