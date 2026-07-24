// SPDX-License-Identifier: GPL-2.0-only
/*
 * Target for the stock-KMI request_module-during-init qualification fixture.
 *
 * @ref LLP 0137#stock-kmi-kernel-module-contract — a distinct target makes
 * an ambient autoload during admitted-module initialization observable.
 */

#include <linux/init.h>
#include <linux/module.h>

#define EXPOSE_AUTOLOAD_TARGET_MARKER 324508639

static int init_marker;
module_param(init_marker, int, 0444);
MODULE_PARM_DESC(init_marker,
	"Nonzero marker set only after the autoload target's init function runs");

static int __init expose_stock_kmi_autoload_target_init(void)
{
	init_marker = EXPOSE_AUTOLOAD_TARGET_MARKER;
	pr_info("EXPOSE_STOCK_KMI_AUTOLOAD_TARGET init marker=%d\n", init_marker);
	return 0;
}

static void __exit expose_stock_kmi_autoload_target_exit(void)
{
	pr_info("EXPOSE_STOCK_KMI_AUTOLOAD_TARGET exit marker=%d\n", init_marker);
	init_marker = 0;
}

module_init(expose_stock_kmi_autoload_target_init);
module_exit(expose_stock_kmi_autoload_target_exit);

MODULE_ALIAS("expose_stock_kmi_autoload_target");
MODULE_AUTHOR("Expose contributors");
MODULE_DESCRIPTION("Stock-KMI request_module-during-init qualification target");
MODULE_LICENSE("GPL");
