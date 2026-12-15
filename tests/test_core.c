#include "cn2_nanocore.h"

#include <assert.h>
#include <limits.h>
#include <stdio.h>
#include <string.h>

static void test_governor_and_meter(void) {
    cn2_config_t cfg = {
        .max_rss_bytes = 64 * 1024 * 1024,
        .max_as_bytes = 128 * 1024 * 1024,
        .budget_microcredits = 1000,
        .idle_timeout_ms = 5000
    };
    cn2_governor_t *gov = NULL;
    assert(cn2_governor_create(&cfg, &gov) == CN2_OK);
    assert(gov != NULL);

    /* Normal usage */
    assert(cn2_governor_record_usage(gov, 100, 1024, 10, 20, 400) == CN2_OK);
    assert(cn2_governor_remaining_budget(gov) == 600);

    /* OOM ceiling rejection */
    assert(cn2_governor_check_alloc(gov, 128 * 1024 * 1024) == CN2_ERR_OOM_CEILING);
    assert(cn2_governor_record_usage(gov, 10, 128 * 1024 * 1024, 1, 1, 10) == CN2_ERR_OOM_CEILING);

    /* Budget hard stop */
    assert(cn2_governor_record_usage(gov, 10, 1024, 1, 1, 601) == CN2_ERR_BUDGET_EXHAUSTED);
    assert(cn2_governor_remaining_budget(gov) == 600);

    /* int64 overflow protection */
    assert(cn2_governor_record_usage(gov, INT64_MAX, 1024, 0, 0, 0) == CN2_ERR_OVERFLOW);

    cn2_meter_t m;
    assert(cn2_governor_get_meter(gov, &m) == CN2_OK);
    assert(m.cpu_us == 100);
    assert(m.peak_rss_bytes == 1024);
    assert(m.tokens_in == 10);
    assert(m.tokens_out == 20);
    assert(m.microcredits_spent == 400);

    cn2_governor_destroy(gov);
}

static void test_mmap_ring_roundtrip(void) {
    cn2_ring_t *ring = NULL;
    assert(cn2_ring_create(NULL, 128, &ring) == CN2_OK);
    assert(ring != NULL);

    const char *msg1 = "nanocore-frame-1";
    const char *msg2 = "nanocore-frame-2-wrap";
    char buf[64];
    size_t out_len = 0;

    assert(cn2_ring_push(ring, msg1, strlen(msg1)) == CN2_OK);
    assert(cn2_ring_pop(ring, buf, sizeof(buf), &out_len) == CN2_OK);
    assert(out_len == strlen(msg1));
    assert(memcmp(buf, msg1, out_len) == 0);

    assert(cn2_ring_push(ring, msg2, strlen(msg2)) == CN2_OK);
    assert(cn2_ring_pop(ring, buf, sizeof(buf), &out_len) == CN2_OK);
    assert(out_len == strlen(msg2));
    assert(memcmp(buf, msg2, out_len) == 0);

    assert(cn2_ring_pop(ring, buf, sizeof(buf), &out_len) == CN2_ERR_RING_EMPTY);
    cn2_ring_destroy(ring);
}

static void test_supervisor_lifecycle(void) {
    cn2_supervisor_t *sup = NULL;
    assert(cn2_supervisor_create(500, &sup) == CN2_OK);
    assert(cn2_supervisor_state(sup) == CN2_STATE_HIBERNATING);

    assert(cn2_supervisor_wake(sup, 1000) == CN2_OK);
    assert(cn2_supervisor_state(sup) == CN2_STATE_ACTIVE);

    int32_t did_hib = 0;
    assert(cn2_supervisor_reap_idle(sup, 1200, &did_hib) == CN2_OK);
    assert(did_hib == 0);
    assert(cn2_supervisor_state(sup) == CN2_STATE_ACTIVE);

    assert(cn2_supervisor_reap_idle(sup, 1500, &did_hib) == CN2_OK);
    assert(did_hib == 1);
    assert(cn2_supervisor_state(sup) == CN2_STATE_HIBERNATING);

    cn2_supervisor_destroy(sup);
}

int main(void) {
    test_governor_and_meter();
    test_mmap_ring_roundtrip();
    test_supervisor_lifecycle();
    printf("test_core: all C11 deterministic core tests passed.\n");
    return 0;
}
