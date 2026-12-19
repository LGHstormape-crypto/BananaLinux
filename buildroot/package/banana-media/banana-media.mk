# Majirefy's BananaOS aarch64 releases. Keep trees unpacked so SquashFS
# deduplicates the shared MPV/FFmpeg libraries across both players.
BANANA_MEDIA_VERSION = 1.2.1-1.1.7-1.0.2
BANANA_MEDIA_SITE = https://github.com/Majirefy/Qmunana/releases/download/v1.2.1
BANANA_MEDIA_SOURCE = Qmunana-1.2.1-aarch64.zip
BANANA_MEDIA_EXTRA_DOWNLOADS = \
	https://github.com/Majirefy/Bilinana/releases/download/v1.1.7/Bilinana-1.1.7-aarch64.zip \
	https://github.com/Majirefy/Manganana/releases/download/v1.0.2/Manganana-1.0.2-aarch64.zip
BANANA_MEDIA_LICENSE = MIT (clients), GPL/LGPL (media libraries), OFL-1.1 (fonts)
BANANA_MEDIA_LICENSE_FILES = LICENSE.Qmunana LICENSE.Bilinana LICENSE.Manganana Qmunana/THIRD_PARTY_NOTICES.md

define BANANA_MEDIA_EXTRACT_CMDS
	set -e; for zip in $(BANANA_MEDIA_SOURCE) $(notdir $(BANANA_MEDIA_EXTRA_DOWNLOADS)); do \
		LC_ALL=C.UTF-8 python3 -m zipfile -e $(BANANA_MEDIA_DL_DIR)/$$zip $(@D); \
	done
	cp $(BR2_EXTERNAL_BANANA_PATH)/package/banana-media/LICENSE.* $(@D)/
endef

define BANANA_MEDIA_INSTALL_TARGET_CMDS
	set -e; for name in Qmunana Bilinana Manganana; do \
		id=$$(echo "$$name" | tr A-Z a-z); \
		dst=$(TARGET_DIR)/usr/share/banana/media/$$id; \
		mkdir -p "$$dst"; \
		cp -a "$(@D)/$$name/." "$$dst/"; \
		chmod 755 "$$dst/launch.sh" "$$dst/bin/$$id"; \
		$(INSTALL) -m 0644 "$(@D)/LICENSE.$$name" "$$dst/LICENSE"; \
		$(INSTALL) -D -m 0644 "$$dst/assets/icon-256.png" "$(TARGET_DIR)/usr/share/banana/cn-icons/$$name.png"; \
	done
endef

$(eval $(generic-package))
