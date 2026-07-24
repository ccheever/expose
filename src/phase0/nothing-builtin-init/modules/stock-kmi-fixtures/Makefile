# The request_module fixture deliberately builds on ordinary host kernels.
# Its two modules are the default.  The signature-policy harness opts into the
# Android-GKI-specific pair so a built-in rfkill on an unrelated host kernel
# cannot turn a request_module build check into a duplicate-export failure.
ifeq ($(EXPOSE_STOCK_KMI_SIGNATURE_FIXTURES),1)
obj-m += expose_stock_kmi_unsigned_control.o
obj-m += expose_stock_kmi_protected_export.o
else
obj-m += expose_stock_kmi_autoload_trigger.o
obj-m += expose_stock_kmi_autoload_target.o
endif
