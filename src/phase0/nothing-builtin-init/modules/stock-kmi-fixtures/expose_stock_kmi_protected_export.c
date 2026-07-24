// SPDX-License-Identifier: GPL-2.0-only
/*
 * Negative control for Android GKI protected-export enforcement.
 *
 * rfkill_alloc is pinned by the Nothing stock-KMI evidence in LLP 0114 as a
 * protected export whose unsigned-module definition was rejected.  The
 * qualification kernel must have CONFIG_RFKILL=m, and the guest does not load
 * rfkill.ko, so this is not an ordinary duplicate-export test.  The definition
 * deliberately uses the kernel's real rfkill_alloc prototype and therefore
 * carries the same modversion type information.  Its body is never called
 * because the Android GKI protected-export check must reject insertion first.
 *
 * @ref LLP 0137#stock-kmi-kernel-module-contract — preserving
 * MODULE_SIG_PROTECT includes an executable denial test, not only a config
 * string or sig_ok trace classification.
 */

#include <linux/init.h>
#include <linux/module.h>
#include <linux/rfkill.h>

struct rfkill *rfkill_alloc(const char *name,
			    struct device *parent,
			    const enum rfkill_type type,
			    const struct rfkill_ops *ops,
			    void *ops_data)
{
	(void)name;
	(void)parent;
	(void)type;
	(void)ops;
	(void)ops_data;
	return NULL;
}
EXPORT_SYMBOL_GPL(rfkill_alloc);

static int __init expose_stock_kmi_protected_export_init(void)
{
	return 0;
}

static void __exit expose_stock_kmi_protected_export_exit(void)
{
}

module_init(expose_stock_kmi_protected_export_init);
module_exit(expose_stock_kmi_protected_export_exit);

MODULE_AUTHOR("Expose contributors");
MODULE_DESCRIPTION("Negative control for MODULE_SIG_PROTECT qualification");
MODULE_LICENSE("GPL");
