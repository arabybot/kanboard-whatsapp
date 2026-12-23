<?php

namespace Kanboard\Plugin\WhatsApp\Controller;

use Kanboard\Controller\BaseController;
use Kanboard\Plugin\WhatsApp\Notification\WhatsApp;

class WhatsAppController extends BaseController
{
    /**
     * Sends a test to the administrator who asks for it. Kanboard does not tell people about their own changes.
     */
    public function test()
    {
        $this->checkCSRFParam();

        $whatsapp = new WhatsApp($this->container);
        $phones = $whatsapp->phones($this->userMetadataModel->get($this->userSession->getId(), 'whatsapp_phone', ''));

        if ($phones === []) {
            $this->flash->failure(t('Write your own number first: your profile, then Integrations.'));
        } else {
            $problem = $whatsapp->send($phones[0], 'Kanboard', t('This is a test. Task notifications will arrive here.'));

            if ($problem === '') {
                $this->flash->success(t('Sent. The message should be on your phone in a few seconds.'));
            } else {
                $this->flash->failure(t('Not sent: %s', $problem));
            }
        }

        $this->response->redirect($this->helper->url->to('ConfigController', 'integrations'));
    }
}
