// SPDX-License-Identifier: GPL-2.0
// @ref LLP 0120#d3-display-up-per-lane - stage0 RM69260 is blocked below KMS, so test SGM rail enablement directly.
#include <linux/delay.h>
#include <linux/err.h>
#include <linux/module.h>
#include <linux/regulator/consumer.h>
#include <linux/string.h>

#define EXPOSE_SGM_MAX_RAILS 8
#define EXPOSE_SGM_MAX_NAME 32
#define EXPOSE_SGM_RAILS_BUF 256

struct expose_sgm_rail {
	char name[EXPOSE_SGM_MAX_NAME];
	struct regulator *reg;
	bool enabled;
};

static char *rails = "SGM_L4M:SGM_L7M:SGM_L2M:SGM_L3M:SGM_L1M";
module_param(rails, charp, 0444);
MODULE_PARM_DESC(rails, "colon- or comma-separated SGM regulator names to force-enable");

static bool set_voltage;
module_param(set_voltage, bool, 0444);
MODULE_PARM_DESC(set_voltage, "set each rail to its stock-observed voltage before enabling");

static int retry_count = 40;
module_param(retry_count, int, 0444);
MODULE_PARM_DESC(retry_count, "number of regulator lookup retry passes");

static int retry_ms = 200;
module_param(retry_ms, int, 0444);
MODULE_PARM_DESC(retry_ms, "delay between regulator lookup retry passes");

static int load_uA;
module_param(load_uA, int, 0444);
MODULE_PARM_DESC(load_uA, "optional regulator load request in microamps");

static struct expose_sgm_rail expose_sgm_rails[EXPOSE_SGM_MAX_RAILS];
static int expose_sgm_rail_count;

static int expose_sgm_target_uv(const char *name)
{
	if (!strcmp(name, "SGM_L1M"))
		return 1000000;
	if (!strcmp(name, "SGM_L2M"))
		return 1200000;
	if (!strcmp(name, "SGM_L3M"))
		return 2192000;
	if (!strcmp(name, "SGM_L4M"))
		return 1792000;
	if (!strcmp(name, "SGM_L5M"))
		return 3096000;
	if (!strcmp(name, "SGM_L6M"))
		return 3296000;
	if (!strcmp(name, "SGM_L7M"))
		return 2792000;
	return 0;
}

static void expose_sgm_parse_rails(void)
{
	static char rail_buf[EXPOSE_SGM_RAILS_BUF];
	char *cursor;
	char *token;

	expose_sgm_rail_count = 0;
	strscpy(rail_buf, rails ? rails : "", sizeof(rail_buf));
	cursor = rail_buf;

	while ((token = strsep(&cursor, ":,")) != NULL) {
		token = strim(token);
		if (*token == '\0')
			continue;
		if (expose_sgm_rail_count >= EXPOSE_SGM_MAX_RAILS) {
			pr_info("expose_sgm_force: ignoring extra rail %s\n", token);
			continue;
		}
		strscpy(expose_sgm_rails[expose_sgm_rail_count].name, token,
			sizeof(expose_sgm_rails[expose_sgm_rail_count].name));
		expose_sgm_rail_count++;
	}
}

static int expose_sgm_lookup_rails(void)
{
	int attempt;
	int i;
	int missing = 0;

	for (attempt = 0; attempt < retry_count; attempt++) {
		missing = 0;
		for (i = 0; i < expose_sgm_rail_count; i++) {
			struct expose_sgm_rail *rail = &expose_sgm_rails[i];
			struct regulator *reg;
			int err;

			if (rail->reg)
				continue;

			reg = regulator_get_optional(NULL, rail->name);
			if (!IS_ERR(reg)) {
				rail->reg = reg;
				pr_info("expose_sgm_force: got %s attempt=%d enabled=%d voltage=%d\n",
					rail->name, attempt, regulator_is_enabled(reg),
					regulator_get_voltage(reg));
				continue;
			}

			err = PTR_ERR(reg);
			missing++;
			if (attempt == 0 || attempt == retry_count - 1 ||
			    (attempt % 5) == 4) {
				pr_info("expose_sgm_force: wait %s attempt=%d err=%d\n",
					rail->name, attempt, err);
			}
		}

		if (missing == 0)
			break;
		if (retry_ms > 0)
			msleep(retry_ms);
	}

	return missing;
}

static int expose_sgm_force_one(struct expose_sgm_rail *rail)
{
	int ret;
	int uv;

	if (!rail->reg)
		return -ENODEV;

	if (set_voltage) {
		uv = expose_sgm_target_uv(rail->name);
		if (uv > 0) {
			ret = regulator_set_voltage(rail->reg, uv, uv);
			pr_info("expose_sgm_force: set_voltage %s uv=%d ret=%d\n",
				rail->name, uv, ret);
			if (ret < 0)
				return ret;
		}
	}

	if (load_uA > 0) {
		ret = regulator_set_load(rail->reg, load_uA);
		pr_info("expose_sgm_force: set_load %s uA=%d ret=%d\n",
			rail->name, load_uA, ret);
	}

	ret = regulator_enable(rail->reg);
	if (ret < 0) {
		pr_info("expose_sgm_force: enable %s ret=%d\n", rail->name, ret);
		return ret;
	}

	rail->enabled = true;
	pr_info("expose_sgm_force: enabled %s is_enabled=%d voltage=%d\n",
		rail->name, regulator_is_enabled(rail->reg),
		regulator_get_voltage(rail->reg));
	return 0;
}

static int __init expose_sgm_force_init(void)
{
	int i;
	int missing;
	int enabled = 0;
	const char *result;

	pr_info("expose_sgm_force: init rails=%s set_voltage=%d retry_count=%d retry_ms=%d load_uA=%d\n",
		rails ? rails : "", set_voltage, retry_count, retry_ms, load_uA);

	expose_sgm_parse_rails();
	if (expose_sgm_rail_count == 0) {
		pr_info("expose_sgm_force: no rails requested\n");
		return 0;
	}

	missing = expose_sgm_lookup_rails();
	for (i = 0; i < expose_sgm_rail_count; i++) {
		if (expose_sgm_force_one(&expose_sgm_rails[i]) == 0)
			enabled++;
	}

	result = missing == 0 && enabled == expose_sgm_rail_count ?
		"all_open" : "not_all_open";
	pr_info("expose_sgm_force: result=%s requested=%d missing=%d enabled=%d\n",
		result, expose_sgm_rail_count, missing, enabled);
	return 0;
}

static void __exit expose_sgm_force_exit(void)
{
	int i;

	for (i = expose_sgm_rail_count - 1; i >= 0; i--) {
		struct expose_sgm_rail *rail = &expose_sgm_rails[i];

		if (rail->enabled) {
			regulator_disable(rail->reg);
			pr_info("expose_sgm_force: disabled %s\n", rail->name);
		}
		if (rail->reg)
			regulator_put(rail->reg);
	}
}

module_init(expose_sgm_force_init);
module_exit(expose_sgm_force_exit);

MODULE_DESCRIPTION("Expose stage0 SGM regulator force-enable helper");
MODULE_LICENSE("GPL");
