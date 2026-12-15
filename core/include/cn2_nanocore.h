#ifndef CN2_NANOCORE_H
#define CN2_NANOCORE_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef enum {
    CN2_OK = 0,
    CN2_ERR_INVALID_ARG = -1,
    CN2_ERR_OOM_CEILING = -2,
    CN2_ERR_BUDGET_EXHAUSTED = -3,
    CN2_ERR_RING_FULL = -4,
    CN2_ERR_RING_EMPTY = -5,
    CN2_ERR_MMAP_FAILED = -6,
    CN2_ERR_RLIMIT_FAILED = -7,
    CN2_ERR_OVERFLOW = -8
} cn2_status_t;

typedef enum {
    CN2_STATE_HIBERNATING = 0,
    CN2_STATE_ACTIVE = 1
} cn2_worker_state_t;

typedef struct {
    int64_t max_rss_bytes;
    int64_t max_as_bytes;
    int64_t budget_microcredits;
    int64_t idle_timeout_ms;
} cn2_config_t;

typedef struct {
    int64_t cpu_us;
    int64_t peak_rss_bytes;
    int64_t tokens_in;
    int64_t tokens_out;
    int64_t microcredits_spent;
} cn2_meter_t;

typedef struct cn2_governor cn2_governor_t;
typedef struct cn2_ring cn2_ring_t;
typedef struct cn2_supervisor cn2_supervisor_t;

/* Memory Governor & int64 Usage Meter */
cn2_status_t cn2_governor_create(const cn2_config_t *cfg, cn2_governor_t **out);
void         cn2_governor_destroy(cn2_governor_t *gov);
cn2_status_t cn2_governor_apply_rlimit(const cn2_governor_t *gov);
cn2_status_t cn2_governor_check_alloc(const cn2_governor_t *gov, int64_t requested_rss_bytes);
cn2_status_t cn2_governor_record_usage(cn2_governor_t *gov,
                                       int64_t cpu_us,
                                       int64_t rss_bytes,
                                       int64_t tokens_in,
                                       int64_t tokens_out,
                                       int64_t microcredits);
cn2_status_t cn2_governor_get_meter(const cn2_governor_t *gov, cn2_meter_t *out);
int64_t      cn2_governor_remaining_budget(const cn2_governor_t *gov);

/* 64-byte cache-line aligned POSIX shm_open / mmap Ring Buffer */
cn2_status_t cn2_ring_create(const char *shm_name, size_t capacity_bytes, cn2_ring_t **out);
void         cn2_ring_destroy(cn2_ring_t *ring);
cn2_status_t cn2_ring_push(cn2_ring_t *ring, const void *data, size_t len);
cn2_status_t cn2_ring_pop(cn2_ring_t *ring, void *out_buf, size_t buf_cap, size_t *out_len);
size_t       cn2_ring_available(const cn2_ring_t *ring);

/* Scale-to-Zero Supervisor */
cn2_status_t cn2_supervisor_create(int64_t idle_timeout_ms, cn2_supervisor_t **out);
void         cn2_supervisor_destroy(cn2_supervisor_t *sup);
cn2_status_t cn2_supervisor_wake(cn2_supervisor_t *sup, int64_t now_ms);
cn2_status_t cn2_supervisor_touch(cn2_supervisor_t *sup, int64_t now_ms);
cn2_status_t cn2_supervisor_reap_idle(cn2_supervisor_t *sup, int64_t now_ms, int32_t *did_hibernate);
cn2_worker_state_t cn2_supervisor_state(const cn2_supervisor_t *sup);

#ifdef __cplusplus
}
#endif

#endif /* CN2_NANOCORE_H */
