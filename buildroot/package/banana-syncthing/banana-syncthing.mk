BANANA_SYNCTHING_VERSION = 2.2.0
BANANA_SYNCTHING_SOURCE = syncthing-linux-arm64-v$(BANANA_SYNCTHING_VERSION).tar.gz
BANANA_SYNCTHING_SITE = https://github.com/syncthing/syncthing/releases/download/v$(BANANA_SYNCTHING_VERSION)
BANANA_SYNCTHING_LICENSE = MPL-2.0
BANANA_SYNCTHING_LICENSE_FILES = LICENSE.txt

define BANANA_SYNCTHING_INSTALL_TARGET_CMDS
	$(INSTALL) -D -m 0755 $(@D)/syncthing $(TARGET_DIR)/usr/bin/syncthing
	$(INSTALL) -D -m 0644 $(@D)/LICENSE.txt $(TARGET_DIR)/usr/share/licenses/syncthing/LICENSE.txt
endef

$(eval $(generic-package))
