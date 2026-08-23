/* Query the tagged modules selected by an AudioReach ACDB graph key vector.
 *
 * This host-side diagnostic deliberately stops at database inspection. It
 * does not open AGM, contact the DSP, or mutate a phone. Build it against the
 * same pinned open AudioReach ACDB sources used by the target binary.
 *
 * @ref LLP 0157#17b-phone-call — reject protected-speaker topologies before
 * any physical route is enabled; an ACDB key change is not safety evidence by
 * itself.
 */

#include <acdb.h>

#include <errno.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define EXPOSE_ACDB_MAX_GRAPH_KEYS 64u

static int expose_copy_path(AcdbFile *file, const char *path)
{
    size_t length = strlen(path) + 1u;

    if (length > sizeof(file->fileName))
        return -1;
    memcpy(file->fileName, path, length);
    file->fileNameLen = (uint32_t)length;
    return 0;
}

static int expose_parse_u32(const char *text, uint32_t *value)
{
    char *end = NULL;
    unsigned long parsed;

    errno = 0;
    parsed = strtoul(text, &end, 0);
    if (errno != 0 || end == text || *end != '\0' || parsed > UINT32_MAX)
        return -1;
    *value = (uint32_t)parsed;
    return 0;
}

static int expose_parse_pair(char *text, AcdbKeyValuePair *pair)
{
    char *separator = strchr(text, '=');
    uint32_t key;
    uint32_t value;

    if (separator == NULL || separator == text || separator[1] == '\0')
        return -1;
    *separator = '\0';
    if (expose_parse_u32(text, &key) != 0 ||
            expose_parse_u32(separator + 1, &value) != 0)
        return -1;
    pair->key = key;
    pair->value = value;
    return 0;
}

static int expose_dump_tags(const AcdbCmdGetTagsFromGkvRsp *response)
{
    const uint8_t *cursor = (const uint8_t *)response->tag_module_list;
    const uint8_t *end = cursor + response->list_size;

    printf("acdb_graph_tags tags=%" PRIu32 " bytes=%" PRIu32 "\n",
        response->num_tags, response->list_size);
    for (uint32_t index = 0; index < response->num_tags; index++) {
        uint32_t tag_id;
        uint32_t num_modules;

        if ((size_t)(end - cursor) < 2u * sizeof(uint32_t))
            return -1;
        memcpy(&tag_id, cursor, sizeof(tag_id));
        cursor += sizeof(tag_id);
        memcpy(&num_modules, cursor, sizeof(num_modules));
        cursor += sizeof(num_modules);
        printf("tag=0x%08" PRIx32 " modules=%" PRIu32 "\n", tag_id,
            num_modules);
        for (uint32_t module = 0; module < num_modules; module++) {
            AcdbModule entry;

            if ((size_t)(end - cursor) < sizeof(entry))
                return -1;
            memcpy(&entry, cursor, sizeof(entry));
            cursor += sizeof(entry);
            printf("  module_id=0x%08" PRIx32 " iid=0x%08" PRIx32 "\n",
                entry.module_id, entry.module_iid);
        }
    }
    return cursor == end ? 0 : -1;
}

int main(int argc, char **argv)
{
    AcdbDataFiles files = {0};
    AcdbKeyValuePair pairs[EXPOSE_ACDB_MAX_GRAPH_KEYS];
    AcdbGraphKeyVector graph = {0};
    AcdbCmdGetTagsFromGkvReq request = {0};
    AcdbCmdGetTagsFromGkvRsp response = {0};
    int32_t status;
    int result = 1;

    if (argc < 4 || (unsigned int)(argc - 3) > EXPOSE_ACDB_MAX_GRAPH_KEYS) {
        fprintf(stderr,
            "usage: %s DATABASE.acdb WORKSPACE.qwsp KEY=VALUE [...]\n",
            argv[0]);
        return 2;
    }
    files.num_files = 2;
    if (expose_copy_path(&files.acdbFiles[0], argv[1]) != 0 ||
            expose_copy_path(&files.acdbFiles[1], argv[2]) != 0) {
        fputs("database path is too long\n", stderr);
        return 2;
    }
    for (int index = 3; index < argc; index++) {
        if (expose_parse_pair(argv[index], &pairs[index - 3]) != 0) {
            fprintf(stderr, "invalid key/value pair: %s\n", argv[index]);
            return 2;
        }
    }
    graph.num_keys = (uint32_t)(argc - 3);
    graph.graph_key_vector = pairs;
    request.graph_key_vector = &graph;

    status = acdb_init(&files, NULL);
    if (status != 0) {
        fprintf(stderr, "acdb_init status=%" PRId32 "\n", status);
        return 1;
    }
    status = acdb_ioctl(ACDB_CMD_GET_TAGS_FROM_GKV, &request,
        sizeof(request), &response, sizeof(response));
    if (status != 0) {
        fprintf(stderr, "acdb_tags_size status=%" PRId32 "\n", status);
        goto out;
    }
    response.tag_module_list = calloc(1, response.list_size);
    if (response.tag_module_list == NULL) {
        fputs("tag response allocation failed\n", stderr);
        goto out;
    }
    status = acdb_ioctl(ACDB_CMD_GET_TAGS_FROM_GKV, &request,
        sizeof(request), &response, sizeof(response));
    if (status != 0) {
        fprintf(stderr, "acdb_tags_data status=%" PRId32 "\n", status);
        goto out;
    }
    if (expose_dump_tags(&response) != 0) {
        fputs("malformed tag response\n", stderr);
        goto out;
    }
    result = 0;

out:
    free(response.tag_module_list);
    status = acdb_deinit();
    if (status != 0) {
        fprintf(stderr, "acdb_deinit status=%" PRId32 "\n", status);
        result = 1;
    }
    return result;
}
