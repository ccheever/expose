// SPDX-License-Identifier: GPL-2.0-only
/*
 * Host/QEMU qualification fixture for the Stage0 stock-KMI autoload seal.
 *
 * @ref LLP 0137#stock-kmi-kernel-module-contract — exercise a real
 * request_module() call synchronously from module initialization.
 */

#include <linux/errno.h>
#include <linux/init.h>
#include <linux/kmod.h>
#include <linux/module.h>

#define EXPOSE_AUTOLOAD_REQUEST "expose_stock_kmi_autoload_target"

static int request_result = -EINPROGRESS;
module_param(request_result, int, 0444);
MODULE_PARM_DESC(request_result,
	"Return value from request_module() during this module's initialization");

static int __init expose_stock_kmi_autoload_trigger_init(void)
{
	int result;

	pr_info("EXPOSE_STOCK_KMI_AUTOLOAD_TRIGGER init request=%s\n",
		EXPOSE_AUTOLOAD_REQUEST);
	result = request_module(EXPOSE_AUTOLOAD_REQUEST);
	request_result = result;
	pr_info("EXPOSE_STOCK_KMI_AUTOLOAD_TRIGGER request_result=%d\n", result);

	/*
	 * The trigger itself remains loadable when autoload is sealed. The
	 * qualification harness attests request_result and the target's absence.
	 */
	return 0;
}

static void __exit expose_stock_kmi_autoload_trigger_exit(void)
{
	pr_info("EXPOSE_STOCK_KMI_AUTOLOAD_TRIGGER exit request_result=%d\n",
		request_result);
}

module_init(expose_stock_kmi_autoload_trigger_init);
module_exit(expose_stock_kmi_autoload_trigger_exit);

MODULE_AUTHOR("Expose contributors");
MODULE_DESCRIPTION("Stock-KMI request_module-during-init qualification trigger");
MODULE_LICENSE("GPL");
