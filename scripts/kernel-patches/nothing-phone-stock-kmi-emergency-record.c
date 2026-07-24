// SPDX-License-Identifier: GPL-2.0-only
/*
 * Built-in, pre-filesystem emergency evidence log for Expose stock-KMI boots.
 *
 * The exact physical range, device number, and provisioning proof are build
 * pins.  The same tuple must be repeated in the expose_emergency_record=
 * command-line parameter before the range is reserved.  There is intentionally
 * no default address and no module form.
 */

#include <linux/build_bug.h>
#include <linux/cdev.h>
#include <linux/device.h>
#include <linux/err.h>
#include <linux/fs.h>
#include <linux/init.h>
#include <linux/io.h>
#include <linux/kernel.h>
#include <linux/memblock.h>
#include <linux/mm.h>
#include <linux/module.h>
#include <linux/mutex.h>
#include <linux/slab.h>
#include <linux/sizes.h>
#include <linux/string.h>
#include <linux/uaccess.h>

#define EXPOSE_DRIVER_NAME "expose_emergency_record"
#define EXPOSE_DEVICE_NAME "expose-emergency-record"
#define EXPOSE_FORMAT_NAME "stock-kmi-emergency-record-v1"

#define EXPOSE_MAGIC 0x0031494d4b535845ULL
#define EXPOSE_COMMIT_MAGIC 0x003154494d4d4f43ULL
#define EXPOSE_RECORD_VERSION 1U
#define EXPOSE_SLOT_SIZE 1024U
#define EXPOSE_MAX_PAYLOAD 512U
#define EXPOSE_MIN_REGION_SIZE (64U * 1024U)
#define EXPOSE_MAX_REGION_SIZE (1024U * 1024U)
#define EXPOSE_PROVISIONING_BYTES 32U

/*
 * @ref LLP 0137#stock-kmi-kernel-module-contract — records are fixed-size,
 * append-only, integrity checked, and committed with a second marker.  A torn
 * or noncanonical committed slot poisons future writes but remains readable.
 */
struct expose_emergency_record {
	__le64 magic;
	__le16 version;
	__le16 header_size;
	__le32 slot_size;
	__le64 sequence;
	__le32 payload_length;
	__le32 payload_crc32;
	__le32 record_crc32;
	__le32 flags;
	u8 provisioning_sha256[EXPOSE_PROVISIONING_BYTES];
	u8 payload[EXPOSE_MAX_PAYLOAD];
	u8 padding[432];
	__le64 commit;
} __packed;

struct expose_file_state {
	u64 written_sequence;
};

enum expose_record_state {
	EXPOSE_RECORD_FREE = 0,
	EXPOSE_RECORD_VALID,
	EXPOSE_RECORD_CORRUPT,
};

static DEFINE_MUTEX(expose_lock);
static phys_addr_t expose_phys;
static size_t expose_region_size;
static void __iomem *expose_region;
static u8 expose_provisioning[EXPOSE_PROVISIONING_BYTES];
static bool expose_parameter_seen;
static bool expose_region_reserved;
static bool expose_writer_open;
static bool expose_poisoned;
static unsigned int expose_first_bad_slot;
static unsigned int expose_valid_records;
static dev_t expose_devt;
static struct cdev expose_cdev;
static struct class *expose_class;
static struct device *expose_device;

static bool __init expose_sha256_is_canonical(const char *value)
{
	size_t index;

	if (!value || strlen(value) != EXPOSE_PROVISIONING_BYTES * 2U)
		return false;
	for (index = 0; index < EXPOSE_PROVISIONING_BYTES * 2U; index++) {
		if (!((value[index] >= '0' && value[index] <= '9') ||
		      (value[index] >= 'a' && value[index] <= 'f')))
			return false;
	}
	return true;
}

static int expose_hex_nibble(char value)
{
	if (value >= '0' && value <= '9')
		return value - '0';
	if (value >= 'a' && value <= 'f')
		return value - 'a' + 10;
	return -EINVAL;
}

static int __init expose_decode_sha256(const char *value, u8 *output)
{
	size_t index;

	if (!expose_sha256_is_canonical(value))
		return -EINVAL;
	for (index = 0; index < EXPOSE_PROVISIONING_BYTES; index++) {
		int high = expose_hex_nibble(value[index * 2U]);
		int low = expose_hex_nibble(value[index * 2U + 1U]);

		if (high < 0 || low < 0)
			return -EINVAL;
		output[index] = (u8)((high << 4) | low);
	}
	return 0;
}

/*
 * @ref LLP 0137#stock-kmi-kernel-module-contract — the second sink may not
 * guess a physical range.  One atomic early parameter must match the reviewed
 * build pins before memblock reserves and removes the range from the linear
 * map.  Any mismatch leaves the character endpoint absent, so stage0 fails
 * its two-sink preflight before module insertion.
 */
static int __init expose_emergency_record_parse(char *value)
{
	char *cursor = value;
	char *base_text;
	char *size_text;
	char *proof_text;
	u64 base;
	u64 size;
	int error;

	if (!value || expose_parameter_seen)
		return -EINVAL;
	expose_parameter_seen = true;
	base_text = strsep(&cursor, ",");
	size_text = strsep(&cursor, ",");
	proof_text = strsep(&cursor, ",");
	if (!base_text || !size_text || !proof_text || cursor ||
	    kstrtou64(base_text, 0, &base) ||
	    kstrtou64(size_text, 0, &size) ||
	    base != (u64)CONFIG_EXPOSE_EMERGENCY_RECORD_PHYS_ADDR ||
	    size != (u64)CONFIG_EXPOSE_EMERGENCY_RECORD_REGION_SIZE ||
	    strcmp(proof_text,
		   CONFIG_EXPOSE_EMERGENCY_RECORD_PROVISIONING_SHA256) ||
	    expose_decode_sha256(proof_text, expose_provisioning) ||
	    (u64)(phys_addr_t)base != base ||
	    size < EXPOSE_MIN_REGION_SIZE ||
	    size > EXPOSE_MAX_REGION_SIZE ||
	    !is_power_of_2(size) ||
	    !IS_ALIGNED(base, SZ_64K) ||
	    !IS_ALIGNED(size, SZ_64K) ||
	    base > U64_MAX - size) {
		pr_err(EXPOSE_DRIVER_NAME ": rejected unreviewed region parameter\n");
		return -EINVAL;
	}
	expose_phys = (phys_addr_t)base;
	expose_region_size = (size_t)size;
	if (!memblock_is_region_memory(expose_phys, expose_region_size) ||
	    memblock_is_region_reserved(expose_phys, expose_region_size)) {
		pr_err(EXPOSE_DRIVER_NAME ": region is not exclusive ordinary memory\n");
		return -EBUSY;
	}
	error = memblock_reserve(expose_phys, expose_region_size);
	if (error) {
		pr_err(EXPOSE_DRIVER_NAME ": memblock reserve failed: %d\n", error);
		return error;
	}
	error = memblock_mark_nomap(expose_phys, expose_region_size);
	if (error) {
		memblock_phys_free(expose_phys, expose_region_size);
		pr_err(EXPOSE_DRIVER_NAME ": memblock nomap failed: %d\n", error);
		return error;
	}
	expose_region_reserved = true;
	return 0;
}
early_param("expose_emergency_record", expose_emergency_record_parse);

static u32 expose_crc32(const u8 *bytes, size_t length)
{
	u32 crc = ~0U;
	size_t index;

	for (index = 0; index < length; index++) {
		unsigned int bit;

		crc ^= bytes[index];
		for (bit = 0; bit < 8U; bit++)
			crc = (crc >> 1) ^ (0xedb88320U & -(crc & 1U));
	}
	return ~crc;
}

static u32 expose_record_crc(struct expose_emergency_record *record)
{
	__le32 saved = record->record_crc32;
	u8 *start = (u8 *)&record->version;
	size_t length = offsetof(struct expose_emergency_record, commit) -
			offsetof(struct expose_emergency_record, version);
	u32 crc;

	record->record_crc32 = 0;
	crc = expose_crc32(start, length);
	record->record_crc32 = saved;
	return crc;
}

static enum expose_record_state
expose_validate_record(struct expose_emergency_record *record,
		       unsigned int slot)
{
	u32 payload_length;
	size_t index;

	if (le64_to_cpu(record->magic) != EXPOSE_MAGIC &&
	    le64_to_cpu(record->commit) != EXPOSE_COMMIT_MAGIC)
		return EXPOSE_RECORD_FREE;
	if (le64_to_cpu(record->magic) != EXPOSE_MAGIC ||
	    le64_to_cpu(record->commit) != EXPOSE_COMMIT_MAGIC ||
	    le16_to_cpu(record->version) != EXPOSE_RECORD_VERSION ||
	    le16_to_cpu(record->header_size) !=
		    offsetof(struct expose_emergency_record, payload) ||
	    le32_to_cpu(record->slot_size) != EXPOSE_SLOT_SIZE ||
	    le64_to_cpu(record->sequence) != (u64)slot + 1U ||
	    le32_to_cpu(record->flags) != 0 ||
	    memcmp(record->provisioning_sha256, expose_provisioning,
		   sizeof(expose_provisioning)))
		return EXPOSE_RECORD_CORRUPT;
	payload_length = le32_to_cpu(record->payload_length);
	if (!payload_length || payload_length > EXPOSE_MAX_PAYLOAD ||
	    expose_crc32(record->payload, payload_length) !=
		    le32_to_cpu(record->payload_crc32) ||
	    expose_record_crc(record) != le32_to_cpu(record->record_crc32))
		return EXPOSE_RECORD_CORRUPT;
	for (index = payload_length; index < sizeof(record->payload); index++) {
		if (record->payload[index])
			return EXPOSE_RECORD_CORRUPT;
	}
	for (index = 0; index < sizeof(record->padding); index++) {
		if (record->padding[index])
			return EXPOSE_RECORD_CORRUPT;
	}
	return EXPOSE_RECORD_VALID;
}

static void expose_io_drain(void __iomem *slot)
{
	/* Order the record bytes before the read that drains posted I/O writes. */
	wmb();
	(void)readl(slot);
	/* Do not validate or reset until the drain read itself has completed. */
	mb();
}

static void expose_read_slot(unsigned int slot,
			     struct expose_emergency_record *record)
{
	void __iomem *source = (u8 __iomem *)expose_region +
			      (size_t)slot * EXPOSE_SLOT_SIZE;

	memcpy_fromio(record, source, sizeof(*record));
}

static int expose_scan_region(void)
{
	struct expose_emergency_record *record;
	unsigned int slot;
	bool saw_free = false;

	record = kmalloc(sizeof(*record), GFP_KERNEL);
	if (!record)
		return -ENOMEM;
	expose_valid_records = 0;
	expose_poisoned = false;
	expose_first_bad_slot = 0;
	for (slot = 0; slot < expose_region_size / EXPOSE_SLOT_SIZE; slot++) {
		enum expose_record_state state;

		expose_read_slot(slot, record);
		state = expose_validate_record(record, slot);
		if (state == EXPOSE_RECORD_FREE) {
			saw_free = true;
			continue;
		}
		if (state == EXPOSE_RECORD_CORRUPT || saw_free) {
			expose_poisoned = true;
			expose_first_bad_slot = slot;
			break;
		}
		expose_valid_records++;
	}
	kfree(record);
	return 0;
}

static int expose_open(struct inode *inode, struct file *file)
{
	struct expose_file_state *state;
	int error = 0;

	if ((file->f_mode & FMODE_WRITE) && !(file->f_flags & O_APPEND))
		return -EPERM;
	state = kzalloc(sizeof(*state), GFP_KERNEL);
	if (!state)
		return -ENOMEM;
	mutex_lock(&expose_lock);
	if ((file->f_mode & FMODE_WRITE) && expose_writer_open)
		error = -EBUSY;
	else if (file->f_mode & FMODE_WRITE)
		expose_writer_open = true;
	mutex_unlock(&expose_lock);
	if (error) {
		kfree(state);
		return error;
	}
	file->private_data = state;
	return 0;
}

static int expose_release(struct inode *inode, struct file *file)
{
	if (file->f_mode & FMODE_WRITE) {
		mutex_lock(&expose_lock);
		expose_writer_open = false;
		mutex_unlock(&expose_lock);
	}
	kfree(file->private_data);
	return 0;
}

static ssize_t expose_read(struct file *file, char __user *buffer,
			   size_t count, loff_t *position)
{
	u8 *bounce;
	struct expose_emergency_record *record;
	size_t available;
	size_t copied = 0;
	size_t chunk_limit;
	ssize_t result = 0;

	if (*position < 0)
		return -EINVAL;
	if ((u64)*position >= expose_region_size || !count)
		return 0;
	available = min_t(size_t, count, expose_region_size - (size_t)*position);
	chunk_limit = min_t(size_t, available, PAGE_SIZE);
	bounce = kmalloc(chunk_limit, GFP_KERNEL);
	if (!bounce)
		return -ENOMEM;
	record = kmalloc(sizeof(*record), GFP_KERNEL);
	if (!record) {
		kfree(bounce);
		return -ENOMEM;
	}
	mutex_lock(&expose_lock);
	while (copied < available) {
		size_t chunk = min_t(size_t, chunk_limit, available - copied);
		size_t filled = 0;

		/*
		 * @ref LLP 0137#stock-kmi-kernel-module-contract — retrieval
		 * exposes only integrity-checked records. Free/corrupt ordinary
		 * DRAM is zero-filled so an evidence capture cannot disclose
		 * unrelated residual memory from the selected range.
		 */
		memset(bounce, 0, chunk);
		while (filled < chunk) {
			size_t absolute = (size_t)*position + copied + filled;
			unsigned int slot = absolute / EXPOSE_SLOT_SIZE;
			size_t slot_offset = absolute % EXPOSE_SLOT_SIZE;
			size_t piece = min_t(size_t, chunk - filled,
					     EXPOSE_SLOT_SIZE - slot_offset);

			expose_read_slot(slot, record);
			if (expose_validate_record(record, slot) ==
			    EXPOSE_RECORD_VALID)
				memcpy(bounce + filled, (u8 *)record + slot_offset,
				       piece);
			filled += piece;
		}
		if (copy_to_user(buffer + copied, bounce, chunk)) {
			result = copied ? (ssize_t)copied : -EFAULT;
			break;
		}
		copied += chunk;
		result = copied;
	}
	if (copied > 0)
		*position += copied;
	mutex_unlock(&expose_lock);
	kfree(record);
	kfree(bounce);
	return result;
}

static int expose_commit_record(unsigned int slot,
				struct expose_emergency_record *record)
{
	struct expose_emergency_record *readback;
	void __iomem *target = (u8 __iomem *)expose_region +
			       (size_t)slot * EXPOSE_SLOT_SIZE;
	int result = -EIO;

	readback = kmalloc(sizeof(*readback), GFP_KERNEL);
	if (!readback)
		return -ENOMEM;

	/* Invalidate both markers before replacing any bytes in a free slot. */
	writeq(0, target + offsetof(struct expose_emergency_record, magic));
	writeq(0, target + offsetof(struct expose_emergency_record, commit));
	expose_io_drain(target);
	memcpy_toio((u8 __iomem *)target + sizeof(record->magic),
		    (u8 *)record + sizeof(record->magic),
		    offsetof(struct expose_emergency_record, commit) -
			    sizeof(record->magic));
	expose_io_drain(target);
	writeq(cpu_to_le64(EXPOSE_MAGIC),
	       target + offsetof(struct expose_emergency_record, magic));
	expose_io_drain(target);
	writeq(cpu_to_le64(EXPOSE_COMMIT_MAGIC),
	       target + offsetof(struct expose_emergency_record, commit));
	expose_io_drain(target);

	expose_read_slot(slot, readback);
	if (expose_validate_record(readback, slot) == EXPOSE_RECORD_VALID &&
	    !memcmp(readback, record, sizeof(*record)))
		result = 0;
	kfree(readback);
	return result;
}

static ssize_t expose_write(struct file *file, const char __user *buffer,
			    size_t count, loff_t *position)
{
	struct expose_emergency_record *record;
	struct expose_file_state *state = file->private_data;
	unsigned int slot;
	ssize_t result;

	if (!count || count > EXPOSE_MAX_PAYLOAD)
		return -EMSGSIZE;
	record = kzalloc(sizeof(*record), GFP_KERNEL);
	if (!record)
		return -ENOMEM;
	if (copy_from_user(record->payload, buffer, count)) {
		kfree(record);
		return -EFAULT;
	}
	mutex_lock(&expose_lock);
	if (expose_poisoned) {
		result = -EUCLEAN;
		goto out;
	}
	slot = expose_valid_records;
	if (slot >= expose_region_size / EXPOSE_SLOT_SIZE) {
		result = -ENOSPC;
		goto out;
	}
	record->version = cpu_to_le16(EXPOSE_RECORD_VERSION);
	record->header_size =
		cpu_to_le16(offsetof(struct expose_emergency_record, payload));
	record->slot_size = cpu_to_le32(EXPOSE_SLOT_SIZE);
	record->sequence = cpu_to_le64((u64)slot + 1U);
	record->payload_length = cpu_to_le32(count);
	record->payload_crc32 =
		cpu_to_le32(expose_crc32(record->payload, count));
	memcpy(record->provisioning_sha256, expose_provisioning,
	       sizeof(expose_provisioning));
	record->record_crc32 = cpu_to_le32(expose_record_crc(record));
	record->magic = cpu_to_le64(EXPOSE_MAGIC);
	record->commit = cpu_to_le64(EXPOSE_COMMIT_MAGIC);
	if (expose_commit_record(slot, record)) {
		expose_poisoned = true;
		expose_first_bad_slot = slot;
		result = -EIO;
		goto out;
	}
	expose_valid_records++;
	state->written_sequence = (u64)slot + 1U;
	result = count;
out:
	mutex_unlock(&expose_lock);
	kfree(record);
	return result;
}

static int expose_fsync(struct file *file, loff_t start, loff_t end,
			int datasync)
{
	struct expose_file_state *state = file->private_data;
	struct expose_emergency_record *record;
	unsigned int slot;
	int result = 0;

	if (!state || !state->written_sequence)
		return -ENODATA;
	record = kmalloc(sizeof(*record), GFP_KERNEL);
	if (!record)
		return -ENOMEM;
	slot = (unsigned int)(state->written_sequence - 1U);
	mutex_lock(&expose_lock);
	expose_io_drain((u8 __iomem *)expose_region +
			(size_t)slot * EXPOSE_SLOT_SIZE);
	expose_read_slot(slot, record);
	if (expose_validate_record(record, slot) != EXPOSE_RECORD_VALID ||
	    le64_to_cpu(record->sequence) != state->written_sequence)
		result = -EIO;
	mutex_unlock(&expose_lock);
	kfree(record);
	return result;
}

static loff_t expose_llseek(struct file *file, loff_t offset, int whence)
{
	return fixed_size_llseek(file, offset, whence, expose_region_size);
}

static const struct file_operations expose_fops = {
	.owner = THIS_MODULE,
	.open = expose_open,
	.release = expose_release,
	.read = expose_read,
	.write = expose_write,
	.fsync = expose_fsync,
	.llseek = expose_llseek,
};

static ssize_t format_show(struct device *device,
			   struct device_attribute *attribute, char *buffer)
{
	return sysfs_emit(buffer, EXPOSE_FORMAT_NAME "\n");
}
static DEVICE_ATTR_RO(format);

static ssize_t physical_address_show(struct device *device,
				     struct device_attribute *attribute,
				     char *buffer)
{
	return sysfs_emit(buffer, "0x%016llx\n", (u64)expose_phys);
}
static DEVICE_ATTR_RO(physical_address);

static ssize_t region_size_show(struct device *device,
				struct device_attribute *attribute, char *buffer)
{
	return sysfs_emit(buffer, "%zu\n", expose_region_size);
}
static DEVICE_ATTR_RO(region_size);

static ssize_t slot_size_show(struct device *device,
			      struct device_attribute *attribute, char *buffer)
{
	return sysfs_emit(buffer, "%u\n", EXPOSE_SLOT_SIZE);
}
static DEVICE_ATTR_RO(slot_size);

static ssize_t max_payload_show(struct device *device,
				struct device_attribute *attribute, char *buffer)
{
	return sysfs_emit(buffer, "%u\n", EXPOSE_MAX_PAYLOAD);
}
static DEVICE_ATTR_RO(max_payload);

static ssize_t provisioning_sha256_show(struct device *device,
					struct device_attribute *attribute,
					char *buffer)
{
	return sysfs_emit(buffer, "%s\n",
			  CONFIG_EXPOSE_EMERGENCY_RECORD_PROVISIONING_SHA256);
}
static DEVICE_ATTR_RO(provisioning_sha256);

static ssize_t record_count_show(struct device *device,
				 struct device_attribute *attribute, char *buffer)
{
	unsigned int count;

	mutex_lock(&expose_lock);
	count = expose_valid_records;
	mutex_unlock(&expose_lock);
	return sysfs_emit(buffer, "%u\n", count);
}
static DEVICE_ATTR_RO(record_count);

static ssize_t poisoned_show(struct device *device,
			     struct device_attribute *attribute, char *buffer)
{
	bool poisoned;

	mutex_lock(&expose_lock);
	poisoned = expose_poisoned;
	mutex_unlock(&expose_lock);
	return sysfs_emit(buffer, "%u\n", poisoned ? 1U : 0U);
}
static DEVICE_ATTR_RO(poisoned);

static ssize_t first_bad_slot_show(struct device *device,
				   struct device_attribute *attribute,
				   char *buffer)
{
	unsigned int slot;

	mutex_lock(&expose_lock);
	slot = expose_first_bad_slot;
	mutex_unlock(&expose_lock);
	return sysfs_emit(buffer, "%u\n", slot);
}
static DEVICE_ATTR_RO(first_bad_slot);

static struct attribute *expose_attributes[] = {
	&dev_attr_format.attr,
	&dev_attr_physical_address.attr,
	&dev_attr_region_size.attr,
	&dev_attr_slot_size.attr,
	&dev_attr_max_payload.attr,
	&dev_attr_provisioning_sha256.attr,
	&dev_attr_record_count.attr,
	&dev_attr_poisoned.attr,
	&dev_attr_first_bad_slot.attr,
	NULL,
};

static const struct attribute_group expose_attribute_group = {
	.attrs = expose_attributes,
};

static const struct attribute_group *expose_attribute_groups[] = {
	&expose_attribute_group,
	NULL,
};

static int __init expose_emergency_record_init(void)
{
	unsigned int major = CONFIG_EXPOSE_EMERGENCY_RECORD_MAJOR;
	unsigned int minor = CONFIG_EXPOSE_EMERGENCY_RECORD_MINOR;
	int error;

	BUILD_BUG_ON(sizeof(struct expose_emergency_record) != EXPOSE_SLOT_SIZE);
	if (!expose_parameter_seen || !expose_region_reserved ||
	    major == 0 || major > 4095U || minor > 1048575U ||
	    !expose_sha256_is_canonical(
		    CONFIG_EXPOSE_EMERGENCY_RECORD_PROVISIONING_SHA256)) {
		pr_err(EXPOSE_DRIVER_NAME ": reviewed command-line provisioning absent\n");
		return -ENODEV;
	}
	expose_region = ioremap(expose_phys, expose_region_size);
	if (!expose_region)
		return -ENOMEM;
	error = expose_scan_region();
	if (error)
		goto unmap;

	expose_devt = MKDEV(major, minor);
	if (MAJOR(expose_devt) != major || MINOR(expose_devt) != minor) {
		error = -ERANGE;
		goto unmap;
	}
	error = register_chrdev_region(expose_devt, 1, EXPOSE_DRIVER_NAME);
	if (error)
		goto unmap;
	cdev_init(&expose_cdev, &expose_fops);
	expose_cdev.owner = THIS_MODULE;
	error = cdev_add(&expose_cdev, expose_devt, 1);
	if (error)
		goto unregister;
	expose_class = class_create(EXPOSE_DRIVER_NAME);
	if (IS_ERR(expose_class)) {
		error = PTR_ERR(expose_class);
		goto delete_cdev;
	}
	expose_device = device_create_with_groups(
		expose_class, NULL, expose_devt, NULL, expose_attribute_groups,
		EXPOSE_DEVICE_NAME);
	if (IS_ERR(expose_device)) {
		error = PTR_ERR(expose_device);
		goto destroy_class;
	}
	pr_info(EXPOSE_DRIVER_NAME
		": ready phys=0x%016llx size=%zu records=%u poisoned=%u dev=%u:%u\n",
		(u64)expose_phys, expose_region_size, expose_valid_records,
		expose_poisoned ? 1U : 0U, major, minor);
	return 0;

destroy_class:
	class_destroy(expose_class);
delete_cdev:
	cdev_del(&expose_cdev);
unregister:
	unregister_chrdev_region(expose_devt, 1);
unmap:
	iounmap(expose_region);
	expose_region = NULL;
	return error;
}
subsys_initcall(expose_emergency_record_init);

MODULE_DESCRIPTION("Expose fail-closed reserved-memory evidence record");
MODULE_LICENSE("GPL");
