#define _POSIX_C_SOURCE 200809L
#include "cn2_nanocore.h"

#include <stdalign.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

#if defined(__unix__) || defined(__APPLE__)
#include <fcntl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>
#endif

typedef struct {
    alignas(64) size_t head;
    alignas(64) size_t tail;
    size_t capacity;
} cn2_ring_hdr_t;

struct cn2_ring {
    cn2_ring_hdr_t *hdr;
    uint8_t        *buf;
    size_t          total_map_bytes;
    int             fd;
    char           *shm_name;
};

static size_t align_up_64(size_t n) {
    return (n + 63u) & ~(size_t)63u;
}

cn2_status_t cn2_ring_create(const char *shm_name, size_t capacity_bytes, cn2_ring_t **out) {
    if (out == NULL || capacity_bytes < 16u) {
        return CN2_ERR_INVALID_ARG;
    }

    size_t cap = align_up_64(capacity_bytes);
    size_t hdr_size = align_up_64(sizeof(cn2_ring_hdr_t));
    size_t total = hdr_size + cap;

    cn2_ring_t *ring = (cn2_ring_t *)calloc(1, sizeof(cn2_ring_t));
    if (ring == NULL) {
        return CN2_ERR_OOM_CEILING;
    }
    ring->fd = -1;
    ring->total_map_bytes = total;

#if defined(__unix__) || defined(__APPLE__)
    void *mem = MAP_FAILED;
    if (shm_name != NULL && shm_name[0] == '/') {
        int fd = shm_open(shm_name, O_CREAT | O_RDWR, 0600);
        if (fd < 0) {
            free(ring);
            return CN2_ERR_MMAP_FAILED;
        }
        if (ftruncate(fd, (off_t)total) != 0) {
            close(fd);
            shm_unlink(shm_name);
            free(ring);
            return CN2_ERR_MMAP_FAILED;
        }
        mem = mmap(NULL, total, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
        if (mem == MAP_FAILED) {
            close(fd);
            shm_unlink(shm_name);
            free(ring);
            return CN2_ERR_MMAP_FAILED;
        }
        ring->fd = fd;
        size_t nlen = strlen(shm_name) + 1u;
        ring->shm_name = (char *)malloc(nlen);
        if (ring->shm_name != NULL) {
            memcpy(ring->shm_name, shm_name, nlen);
        }
    } else {
        mem = mmap(NULL, total, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
        if (mem == MAP_FAILED) {
            free(ring);
            return CN2_ERR_MMAP_FAILED;
        }
    }
    ring->hdr = (cn2_ring_hdr_t *)mem;
#else
    (void)shm_name;
    void *mem = calloc(1, total);
    if (mem == NULL) {
        free(ring);
        return CN2_ERR_MMAP_FAILED;
    }
    ring->hdr = (cn2_ring_hdr_t *)mem;
#endif

    ring->hdr->head = 0;
    ring->hdr->tail = 0;
    ring->hdr->capacity = cap;
    ring->buf = ((uint8_t *)ring->hdr) + hdr_size;
    *out = ring;
    return CN2_OK;
}

void cn2_ring_destroy(cn2_ring_t *ring) {
    if (ring == NULL) {
        return;
    }
#if defined(__unix__) || defined(__APPLE__)
    if (ring->hdr != NULL) {
        munmap(ring->hdr, ring->total_map_bytes);
    }
    if (ring->fd >= 0) {
        close(ring->fd);
    }
    if (ring->shm_name != NULL) {
        shm_unlink(ring->shm_name);
        free(ring->shm_name);
    }
#else
    free(ring->hdr);
#endif
    free(ring);
}

static size_t ring_used(const cn2_ring_hdr_t *h) {
    if (h->head >= h->tail) {
        return h->head - h->tail;
    }
    return h->capacity - (h->tail - h->head);
}

size_t cn2_ring_available(const cn2_ring_t *ring) {
    if (ring == NULL || ring->hdr == NULL) {
        return 0;
    }
    return ring_used(ring->hdr);
}

static void ring_write_bytes(cn2_ring_t *ring, size_t pos, const uint8_t *src, size_t len) {
    size_t cap = ring->hdr->capacity;
    size_t first = cap - pos;
    if (first >= len) {
        memcpy(ring->buf + pos, src, len);
    } else {
        memcpy(ring->buf + pos, src, first);
        memcpy(ring->buf, src + first, len - first);
    }
}

static void ring_read_bytes(const cn2_ring_t *ring, size_t pos, uint8_t *dst, size_t len) {
    size_t cap = ring->hdr->capacity;
    size_t first = cap - pos;
    if (first >= len) {
        memcpy(dst, ring->buf + pos, len);
    } else {
        memcpy(dst, ring->buf + pos, first);
        memcpy(dst + first, ring->buf, len - first);
    }
}

cn2_status_t cn2_ring_push(cn2_ring_t *ring, const void *data, size_t len) {
    if (ring == NULL || data == NULL || len == 0 || len > UINT32_MAX) {
        return CN2_ERR_INVALID_ARG;
    }

    cn2_ring_hdr_t *h = ring->hdr;
    size_t frame_len = sizeof(uint32_t) + len;
    size_t used = ring_used(h);
    size_t free_space = (h->capacity - 1u) - used;

    if (frame_len > free_space) {
        return CN2_ERR_RING_FULL;
    }

    uint32_t hdr_len = (uint32_t)len;
    size_t pos = h->head;
    ring_write_bytes(ring, pos, (const uint8_t *)&hdr_len, sizeof(uint32_t));
    pos = (pos + sizeof(uint32_t)) % h->capacity;
    ring_write_bytes(ring, pos, (const uint8_t *)data, len);
    h->head = (pos + len) % h->capacity;
    return CN2_OK;
}

cn2_status_t cn2_ring_pop(cn2_ring_t *ring, void *out_buf, size_t buf_cap, size_t *out_len) {
    if (ring == NULL || out_buf == NULL || out_len == NULL) {
        return CN2_ERR_INVALID_ARG;
    }

    cn2_ring_hdr_t *h = ring->hdr;
    size_t used = ring_used(h);
    if (used < sizeof(uint32_t)) {
        return CN2_ERR_RING_EMPTY;
    }

    uint32_t hdr_len = 0;
    size_t pos = h->tail;
    ring_read_bytes(ring, pos, (uint8_t *)&hdr_len, sizeof(uint32_t));

    if ((size_t)hdr_len > buf_cap) {
        return CN2_ERR_INVALID_ARG;
    }

    pos = (pos + sizeof(uint32_t)) % h->capacity;
    ring_read_bytes(ring, pos, (uint8_t *)out_buf, (size_t)hdr_len);
    h->tail = (pos + (size_t)hdr_len) % h->capacity;
    *out_len = (size_t)hdr_len;
    return CN2_OK;
}
