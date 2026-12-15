#include "cn2_nanocore.h"

#include <limits.h>
#include <stddef.h>

const cn2_config_t *cn2_governor_cfg_ptr(const cn2_governor_t *gov);
cn2_meter_t        *cn2_governor_meter_ptr(cn2_governor_t *gov);

static int add_i64_checked(int64_t a, int64_t b, int64_t *out) {
    if (b > 0 && a > INT64_MAX - b) {
        return 0;
    }
    if (b < 0 && a < INT64_MIN - b) {
        return 0;
    }
    *out = a + b;
    return 1;
}

cn2_status_t cn2_governor_record_usage(cn2_governor_t *gov,
                                       int64_t cpu_us,
                                       int64_t rss_bytes,
                                       int64_t tokens_in,
                                       int64_t tokens_out,
                                       int64_t microcredits) {
    if (gov == NULL) {
        return CN2_ERR_INVALID_ARG;
    }
    if (cpu_us < 0 || rss_bytes < 0 || tokens_in < 0 || tokens_out < 0 || microcredits < 0) {
        return CN2_ERR_INVALID_ARG;
    }

    const cn2_config_t *cfg = cn2_governor_cfg_ptr(gov);
    cn2_meter_t *m = cn2_governor_meter_ptr(gov);

    if (rss_bytes > cfg->max_rss_bytes) {
        return CN2_ERR_OOM_CEILING;
    }

    int64_t next_cpu = 0;
    int64_t next_in = 0;
    int64_t next_out = 0;
    int64_t next_credits = 0;

    if (!add_i64_checked(m->cpu_us, cpu_us, &next_cpu) ||
        !add_i64_checked(m->tokens_in, tokens_in, &next_in) ||
        !add_i64_checked(m->tokens_out, tokens_out, &next_out) ||
        !add_i64_checked(m->microcredits_spent, microcredits, &next_credits)) {
        return CN2_ERR_OVERFLOW;
    }

    if (next_credits > cfg->budget_microcredits) {
        return CN2_ERR_BUDGET_EXHAUSTED;
    }

    m->cpu_us = next_cpu;
    m->tokens_in = next_in;
    m->tokens_out = next_out;
    m->microcredits_spent = next_credits;
    if (rss_bytes > m->peak_rss_bytes) {
        m->peak_rss_bytes = rss_bytes;
    }

    return CN2_OK;
}

cn2_status_t cn2_governor_get_meter(const cn2_governor_t *gov, cn2_meter_t *out) {
    if (gov == NULL || out == NULL) {
        return CN2_ERR_INVALID_ARG;
    }
    *out = *cn2_governor_meter_ptr((cn2_governor_t *)gov);
    return CN2_OK;
}

int64_t cn2_governor_remaining_budget(const cn2_governor_t *gov) {
    if (gov == NULL) {
        return -1;
    }
    const cn2_config_t *cfg = cn2_governor_cfg_ptr(gov);
    const cn2_meter_t *m = cn2_governor_meter_ptr((cn2_governor_t *)gov);
    return cfg->budget_microcredits - m->microcredits_spent;
}
