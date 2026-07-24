// SPDX-License-Identifier: GPL-2.0-only
/*
 * Positive control for the Android GKI protected-export qualification test.
 *
 * The module is deliberately unsigned and exports no symbols.  Under
 * CONFIG_MODULE_SIG_PROTECT=y that is the narrow positive case: the module
 * may load because it neither accesses nor attempts to replace a protected
 * GKI symbol.  A novel export is not a valid positive control because Android
 * GKI's generated export policy may reject it independently of module init.
 *
 * @ref LLP 0137#stock-kmi-kernel-module-contract — unsigned modules may be
 * admitted only when their exact sig_ok class and protected-symbol behavior
 * match the reviewed MODULE_SIG_PROTECT policy.
 */

#include <linux/init.h>
#include <linux/module.h>

static int __init expose_stock_kmi_unsigned_control_init(void)
{
	return 0;
}

static void __exit expose_stock_kmi_unsigned_control_exit(void)
{
}

module_init(expose_stock_kmi_unsigned_control_init);
module_exit(expose_stock_kmi_unsigned_control_exit);

MODULE_AUTHOR("Expose contributors");
MODULE_DESCRIPTION("Unsigned no-export control for MODULE_SIG_PROTECT qualification");
MODULE_LICENSE("GPL");
