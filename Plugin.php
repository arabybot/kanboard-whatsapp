<?php

namespace Kanboard\Plugin\WhatsApp;

use Kanboard\Core\Plugin\Base;
use Kanboard\Core\Security\Role;
use Kanboard\Core\Translator;

class Plugin extends Base
{
    public function initialize()
    {
        $this->template->hook->attach('template:config:integrations', 'WhatsApp:config/integration');
        $this->template->hook->attach('template:project:integrations', 'WhatsApp:project/integration');
        $this->template->hook->attach('template:user:integrations', 'WhatsApp:user/integration');

        $this->userNotificationTypeModel->setType('whatsapp', 'WhatsApp', '\Kanboard\Plugin\WhatsApp\Notification\WhatsApp');
        $this->projectNotificationTypeModel->setType('whatsapp', 'WhatsApp', '\Kanboard\Plugin\WhatsApp\Notification\WhatsApp');

        $this->applicationAccessMap->add('WhatsAppController', '*', Role::APP_ADMIN);
    }

    public function onStartup()
    {
        Translator::load($this->languageModel->getCurrentLanguage(), __DIR__.'/Locale');
    }

    public function getPluginName()
    {
        return 'WhatsApp';
    }

    public function getPluginDescription()
    {
        return t('Task notifications on WhatsApp, from your own business number');
    }

    public function getPluginAuthor()
    {
        return 'ArabyBot';
    }

    public function getPluginVersion()
    {
        return '1.0.1';
    }

    public function getPluginHomepage()
    {
        return 'https://github.com/arabybot/kanboard-whatsapp';
    }

    public function getCompatibleVersion()
    {
        return '>=1.2.40';
    }
}
