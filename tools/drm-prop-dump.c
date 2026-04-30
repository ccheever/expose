// Read-only DRM/KMS property dumper for live Android/state comparisons.
// @ref LLP 0120#d3-display-up-per-lane - stock Android KMS state is the reference for remaining RM69260 D3 gaps.

#define _GNU_SOURCE

#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>
#include <drm/drm.h>
#include <drm/drm_mode.h>

static const char *object_type_name(uint32_t type) {
    switch (type) {
    case DRM_MODE_OBJECT_CONNECTOR:
        return "connector";
    case DRM_MODE_OBJECT_CRTC:
        return "crtc";
    case DRM_MODE_OBJECT_PLANE:
        return "plane";
    case DRM_MODE_OBJECT_FB:
        return "fb";
    case DRM_MODE_OBJECT_BLOB:
        return "blob";
    default:
        return "object";
    }
}

static const char *prop_type_name(uint32_t flags) {
    if ((flags & DRM_MODE_PROP_RANGE) != 0) {
        return "range";
    }
    if ((flags & DRM_MODE_PROP_ENUM) != 0) {
        return "enum";
    }
    if ((flags & DRM_MODE_PROP_BLOB) != 0) {
        return "blob";
    }
    if ((flags & DRM_MODE_PROP_BITMASK) != 0) {
        return "bitmask";
    }
    if ((flags & DRM_MODE_PROP_OBJECT) != 0) {
        return "object";
    }
    if ((flags & DRM_MODE_PROP_SIGNED_RANGE) != 0) {
        return "signed-range";
    }
    return "scalar";
}

static int set_client_cap(int fd, uint64_t capability, uint64_t value) {
    struct drm_set_client_cap cap;

    memset(&cap, 0, sizeof(cap));
    cap.capability = capability;
    cap.value = value;
    return ioctl(fd, DRM_IOCTL_SET_CLIENT_CAP, &cap);
}

static void dump_blob(int fd, uint32_t blob_id) {
    struct drm_mode_get_blob blob;
    unsigned char *data;
    uint32_t i;
    uint32_t limit;

    if (blob_id == 0) {
        return;
    }
    memset(&blob, 0, sizeof(blob));
    blob.blob_id = blob_id;
    if (ioctl(fd, DRM_IOCTL_MODE_GETPROPBLOB, &blob) != 0 || blob.length == 0) {
        printf(" blob_id=%u blob_error=%d", blob_id, errno);
        return;
    }
    data = calloc(1, blob.length);
    if (data == 0) {
        printf(" blob_id=%u blob_len=%u blob_alloc=failed", blob_id, blob.length);
        return;
    }
    blob.data = (uint64_t)(uintptr_t)data;
    if (ioctl(fd, DRM_IOCTL_MODE_GETPROPBLOB, &blob) != 0) {
        printf(" blob_id=%u blob_len=%u blob_read_error=%d", blob_id, blob.length, errno);
        free(data);
        return;
    }
    printf(" blob_id=%u blob_len=%u blob_hex=", blob_id, blob.length);
    limit = blob.length < 64 ? blob.length : 64;
    for (i = 0; i < limit; i++) {
        printf("%02x", data[i]);
    }
    if (blob.length > limit) {
        printf("...");
    }
    free(data);
}

static void dump_property(int fd, uint32_t object_id, uint32_t object_type,
        uint32_t prop_id, uint64_t current_value) {
    struct drm_mode_get_property prop;
    struct drm_mode_property_enum *enums = 0;
    uint64_t *values = 0;
    uint32_t i;

    memset(&prop, 0, sizeof(prop));
    prop.prop_id = prop_id;
    if (ioctl(fd, DRM_IOCTL_MODE_GETPROPERTY, &prop) != 0) {
        printf("prop object=%s:%u id=%u error=%d\n",
            object_type_name(object_type), object_id, prop_id, errno);
        return;
    }
    if (prop.count_values != 0) {
        values = calloc(prop.count_values, sizeof(*values));
    }
    if (prop.count_enum_blobs != 0) {
        enums = calloc(prop.count_enum_blobs, sizeof(*enums));
    }
    if ((prop.count_values != 0 && values == 0) ||
            (prop.count_enum_blobs != 0 && enums == 0)) {
        printf("prop object=%s:%u id=%u name=%s alloc=failed\n",
            object_type_name(object_type), object_id, prop_id, prop.name);
        free(values);
        free(enums);
        return;
    }
    prop.values_ptr = (uint64_t)(uintptr_t)values;
    prop.enum_blob_ptr = (uint64_t)(uintptr_t)enums;
    if (ioctl(fd, DRM_IOCTL_MODE_GETPROPERTY, &prop) != 0) {
        printf("prop object=%s:%u id=%u name=%s detail_error=%d\n",
            object_type_name(object_type), object_id, prop_id, prop.name, errno);
        free(values);
        free(enums);
        return;
    }

    printf("prop object=%s:%u id=%u name=%s type=%s flags=0x%x value=%llu",
        object_type_name(object_type), object_id, prop_id, prop.name,
        prop_type_name(prop.flags), prop.flags,
        (unsigned long long)current_value);
    if ((prop.flags & (DRM_MODE_PROP_RANGE | DRM_MODE_PROP_SIGNED_RANGE)) != 0 &&
            prop.count_values >= 2) {
        printf(" range=%lld..%lld",
            (long long)values[0], (long long)values[1]);
    }
    if ((prop.flags & (DRM_MODE_PROP_ENUM | DRM_MODE_PROP_BITMASK)) != 0) {
        printf(" enums=");
        for (i = 0; i < prop.count_enum_blobs; i++) {
            printf("%s%llu:%s", i == 0 ? "" : ",",
                (unsigned long long)enums[i].value, enums[i].name);
        }
    }
    if ((prop.flags & DRM_MODE_PROP_BLOB) != 0) {
        dump_blob(fd, (uint32_t)current_value);
    }
    printf("\n");
    free(values);
    free(enums);
}

static int dump_object(int fd, uint32_t object_type, uint32_t object_id) {
    struct drm_mode_obj_get_properties props;
    uint32_t *prop_ids;
    uint64_t *values;
    uint32_t i;

    memset(&props, 0, sizeof(props));
    props.obj_id = object_id;
    props.obj_type = object_type;
    if (ioctl(fd, DRM_IOCTL_MODE_OBJ_GETPROPERTIES, &props) != 0) {
        fprintf(stderr, "getprops %s:%u failed: %s\n",
            object_type_name(object_type), object_id, strerror(errno));
        return -1;
    }
    prop_ids = calloc(props.count_props, sizeof(*prop_ids));
    values = calloc(props.count_props, sizeof(*values));
    if ((props.count_props != 0 && prop_ids == 0) ||
            (props.count_props != 0 && values == 0)) {
        fprintf(stderr, "alloc getprops %s:%u failed\n",
            object_type_name(object_type), object_id);
        free(prop_ids);
        free(values);
        return -1;
    }
    props.props_ptr = (uint64_t)(uintptr_t)prop_ids;
    props.prop_values_ptr = (uint64_t)(uintptr_t)values;
    if (ioctl(fd, DRM_IOCTL_MODE_OBJ_GETPROPERTIES, &props) != 0) {
        fprintf(stderr, "getprops detail %s:%u failed: %s\n",
            object_type_name(object_type), object_id, strerror(errno));
        free(prop_ids);
        free(values);
        return -1;
    }
    printf("object type=%s id=%u props=%u\n",
        object_type_name(object_type), object_id, props.count_props);
    for (i = 0; i < props.count_props; i++) {
        dump_property(fd, object_id, object_type, prop_ids[i], values[i]);
    }
    free(prop_ids);
    free(values);
    return 0;
}

static int dump_resources(int fd) {
    struct drm_mode_card_res res;
    struct drm_mode_get_connector conn;
    struct drm_mode_crtc crtc;
    struct drm_mode_get_plane_res plane_res;
    struct drm_mode_get_plane plane;
    uint64_t *connectors = 0;
    uint64_t *crtcs = 0;
    uint64_t *planes = 0;
    uint32_t i;

    memset(&res, 0, sizeof(res));
    if (ioctl(fd, DRM_IOCTL_MODE_GETRESOURCES, &res) != 0) {
        fprintf(stderr, "getresources failed: %s\n", strerror(errno));
        return -1;
    }
    connectors = calloc(res.count_connectors, sizeof(*connectors));
    crtcs = calloc(res.count_crtcs, sizeof(*crtcs));
    if ((res.count_connectors != 0 && connectors == 0) ||
            (res.count_crtcs != 0 && crtcs == 0)) {
        fprintf(stderr, "alloc resources failed\n");
        free(connectors);
        free(crtcs);
        return -1;
    }
    res.connector_id_ptr = (uint64_t)(uintptr_t)connectors;
    res.crtc_id_ptr = (uint64_t)(uintptr_t)crtcs;
    if (ioctl(fd, DRM_IOCTL_MODE_GETRESOURCES, &res) != 0) {
        fprintf(stderr, "getresources detail failed: %s\n", strerror(errno));
        free(connectors);
        free(crtcs);
        return -1;
    }
    printf("resources connectors=%u crtcs=%u encoders=%u fbs=%u\n",
        res.count_connectors, res.count_crtcs, res.count_encoders, res.count_fbs);
    for (i = 0; i < res.count_connectors; i++) {
        memset(&conn, 0, sizeof(conn));
        conn.connector_id = (uint32_t)connectors[i];
        if (ioctl(fd, DRM_IOCTL_MODE_GETCONNECTOR, &conn) == 0) {
            printf("connector id=%u type=%u type_id=%u state=%u encoder=%u modes=%u props=%u\n",
                conn.connector_id, conn.connector_type, conn.connector_type_id,
                conn.connection, conn.encoder_id, conn.count_modes, conn.count_props);
        }
    }
    for (i = 0; i < res.count_crtcs; i++) {
        memset(&crtc, 0, sizeof(crtc));
        crtc.crtc_id = (uint32_t)crtcs[i];
        if (ioctl(fd, DRM_IOCTL_MODE_GETCRTC, &crtc) == 0) {
            printf("crtc id=%u fb=%u x=%u y=%u gamma=%u mode_valid=%u mode=%ux%u@%u name=%s\n",
                crtc.crtc_id, crtc.fb_id, crtc.x, crtc.y, crtc.gamma_size,
                crtc.mode_valid, crtc.mode.hdisplay, crtc.mode.vdisplay,
                crtc.mode.vrefresh, crtc.mode.name);
        }
    }

    memset(&plane_res, 0, sizeof(plane_res));
    if (ioctl(fd, DRM_IOCTL_MODE_GETPLANERESOURCES, &plane_res) != 0) {
        free(connectors);
        free(crtcs);
        return 0;
    }
    planes = calloc(plane_res.count_planes, sizeof(*planes));
    if (plane_res.count_planes != 0 && planes == 0) {
        free(connectors);
        free(crtcs);
        return -1;
    }
    plane_res.plane_id_ptr = (uint64_t)(uintptr_t)planes;
    if (ioctl(fd, DRM_IOCTL_MODE_GETPLANERESOURCES, &plane_res) == 0) {
        printf("planes count=%u\n", plane_res.count_planes);
        for (i = 0; i < plane_res.count_planes; i++) {
            memset(&plane, 0, sizeof(plane));
            plane.plane_id = (uint32_t)planes[i];
            if (ioctl(fd, DRM_IOCTL_MODE_GETPLANE, &plane) == 0) {
                printf("plane id=%u crtc=%u fb=%u possible=0x%x formats=%u\n",
                    plane.plane_id, plane.crtc_id, plane.fb_id,
                    plane.possible_crtcs, plane.count_format_types);
            }
        }
    }
    free(planes);
    free(connectors);
    free(crtcs);
    return 0;
}

static uint32_t parse_object_type(const char *text) {
    if (strcmp(text, "connector") == 0 || strcmp(text, "conn") == 0) {
        return DRM_MODE_OBJECT_CONNECTOR;
    }
    if (strcmp(text, "crtc") == 0) {
        return DRM_MODE_OBJECT_CRTC;
    }
    if (strcmp(text, "plane") == 0) {
        return DRM_MODE_OBJECT_PLANE;
    }
    return 0;
}

int main(int argc, char **argv) {
    const char *card = argc > 1 ? argv[1] : "/dev/dri/card0";
    int fd;
    int i;

    fd = open(card, O_RDWR | O_CLOEXEC);
    if (fd < 0 && errno == EACCES) {
        fd = open(card, O_RDONLY | O_CLOEXEC);
    }
    if (fd < 0) {
        fprintf(stderr, "open %s failed: %s\n", card, strerror(errno));
        return 1;
    }
    (void)set_client_cap(fd, DRM_CLIENT_CAP_ATOMIC, 1);
    (void)set_client_cap(fd, DRM_CLIENT_CAP_UNIVERSAL_PLANES, 1);

    if (argc == 2) {
        int rc = dump_resources(fd);
        close(fd);
        return rc == 0 ? 0 : 1;
    }
    for (i = 2; i + 1 < argc; i += 2) {
        uint32_t type = parse_object_type(argv[i]);
        uint32_t id = (uint32_t)strtoul(argv[i + 1], 0, 0);
        if (type == 0 || id == 0) {
            fprintf(stderr, "usage: %s [card] [connector ID] [crtc ID] [plane ID]...\n", argv[0]);
            close(fd);
            return 1;
        }
        if (dump_object(fd, type, id) != 0) {
            close(fd);
            return 1;
        }
    }
    close(fd);
    return 0;
}
