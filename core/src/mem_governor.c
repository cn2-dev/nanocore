#define _POSIX_C_SOURCE 200809L
#include "cn2_nanocore.h"

#include <stdlib.h>
#include <stdio.h>  // for fopen
#include <stdbool.h>
#if defined(__unix__) || defined(__APPLE__)
#include <sys/resource.h>
#endif

struct cn2_governor {
    cn2_config_t cfg;
    cn2_meter_t  meter;
};

cn2_status_t cn2_governor_create(const cn2_config_t *cfg, cn2_governor_t **out) {
    if (cfg == NULL || out == NULL) {
        return CN2_ERR_INVALID_ARG;
    }
    if (cfg->max_rss_bytes <= 0 || cfg->max_as_bytes <= 0 ||
        cfg->budget_microcredits < 0 || cfg->idle_timeout_ms < 0) {
        return CN2_ERR_INVALID_ARG;
    }
    if (cfg->max_rss_bytes > cfg->max_as_bytes) {
        return CN2_ERR_INVALID_ARG;
    }

    cn2_governor_t *gov = (cn2_governor_t *)calloc(1, sizeof(cn2_governor_t));
    if (gov == NULL) {
        return CN2_ERR_OOM_CEILING;
    }
    gov->cfg = *cfg;
    *out = gov;
    return CN2_OK;
}

void cn2_governor_destroy(cn2_governor_t *gov) {
    free(gov);
}

cn2_status_t cn2_governor_apply_rlimit(const cn2_governor_t *gov) {
    if (gov == NULL) {
        return CN2_ERR_INVALID_ARG;
    }

#if defined(__unix__) || defined(__APPLE__)
    // Detect cgroup v2 availability (memory.max file exists)
    bool cgroup_v2_enabled = false;
    FILE *fs = fopen("/sys/fs/cgroup/memory.max", "r");
    if (fs) {
        char buf[64];
        if (fgets(buf, sizeof(buf), fs) != NULL && buf[0] != '\n') {
            cgroup_v2_enabled = true;
        }
        fclose(fs);
    }

    if (cgroup_v2_enabled) {
        // cgroup v2: rely on cgroup memory limits; do not set RLIMIT_AS
        return CN2_OK;
    }
#endif

#if defined(__unix__) || defined(__APPLE__)
    struct rlimit rl;
    rl.rlim_cur = (rlim_t)gov->cfg.max_as_bytes;
    rl.rlim_max = (rlim_t)gov->cfg.max_as_bytes;
    if (setrlimit(RLIMIT_AS, &rl) != 0) {
        return CN2_ERR_RLIMIT_FAILED;
    }
#endif
    return CN2_OK;
}

cn2_status_t cn2_governor_check_alloc(const cn2_governor_t *gov, int64_t requested_rss_bytes) {
    if (gov == NULL || requested_rss_bytes < 0) {
        return CN2_ERR_INVALID_ARG;
    }
    if (requested_rss_bytes > gov->cfg.max_rss_bytes) {
        return CN2_ERR_OOM_CEILING;
    }
    return CN2_OK;
}

/* Internal accessor for usage_meter.c */
const cn2_config_t *cn2_governor_cfg_ptr(const cn2_governor_t *gov) {
    return &gov->cfg;
}

cn2_meter_t *cn2_governor_meter_ptr(cn2_governor_t *gov) {
    return &gov->meter;
}