<?php

namespace Kanboard\Plugin\WhatsApp\Notification;

use Kanboard\Core\Base;
use Kanboard\Core\Http\ClientException;
use Kanboard\Core\Http\InvalidStatusException;
use Kanboard\Core\Notification\NotificationInterface;
use Kanboard\Model\TaskModel;

/**
 * Sends notifications to WhatsApp through ArabyBot's API, with a template that Meta approved.
 */
class WhatsApp extends Base implements NotificationInterface
{
    const API = 'https://app.arabybot.com/api/v1/messages/template';
    const MOST_PHONES = 10;

    public function notifyUser(array $user, $event_name, array $event_data)
    {
        $phones = $this->phones($this->userMetadataModel->get($user['id'], 'whatsapp_phone', ''));

        if ($phones !== []) {
            $this->notify(array_slice($phones, 0, 1), $event_name, $event_data);
        }
    }

    public function notifyProject(array $project, $event_name, array $event_data)
    {
        $this->notify($this->phones($this->projectMetadataModel->get($project['id'], 'whatsapp_phones', '')), $event_name, $event_data);
    }

    /**
     * Sends one message. Returns an empty string, or the reason it was not sent.
     */
    public function send($phone, $title, $details)
    {
        $key = $this->key();

        if ($key === '') {
            return 'the ArabyBot key is missing';
        }

        $message = [
            'to' => $phone,
            'template' => $this->configModel->get('whatsapp_template') ?: 'kanboard_task',
            'language' => $this->configModel->get('whatsapp_language') ?: 'en',
            'variables' => [$this->line($title, 200), $this->line($details, 700)],
        ];
        $from = $this->digits($this->configModel->get('whatsapp_from', ''));

        if ($from !== '') {
            $message['from'] = $from;
        }

        try {
            // The last argument: the key goes to this address only, never on to another one.
            $this->httpClient->postJson($this->address(), $message, ['Authorization: Bearer '.$key], true, false);
        } catch (InvalidStatusException $e) {
            $answer = json_decode($e->getBody(), true);
            $reason = is_array($answer) && isset($answer['error']) ? $answer['error'] : [];
            $reason = is_array($reason) ? ($reason['message'] ?? $reason['code'] ?? '') : $reason;

            return trim('ArabyBot answered HTTP '.$e->getStatusCode().'. '.$this->line((string) $reason, 300));
        } catch (ClientException $e) {
            return 'ArabyBot could not be reached';
        }

        return '';
    }

    /**
     * The phone numbers in a text, as WhatsApp wants them: the country code first, digits only.
     */
    public function phones($text)
    {
        $phones = array_map([$this, 'digits'], preg_split('/[,;\r\n]+/', (string) $text));

        return array_slice(array_values(array_unique(array_filter($phones, static function ($phone) {
            return preg_match('/^[1-9]\d{7,14}$/', $phone) === 1;
        }))), 0, self::MOST_PHONES);
    }

    private function notify(array $phones, $event_name, array $event_data)
    {
        if ($phones === []) {
            return;
        }

        list($title, $details) = $this->text($event_name, $event_data);

        foreach ($phones as $phone) {
            $problem = $this->send($phone, $title, $details);

            if ($problem !== '') {
                $this->logger->error('WhatsApp: message to '.substr($phone, 0, 4).'...'.substr($phone, -3).' not sent: '.$problem);
            }
        }
    }

    /**
     * What the message says: the project and the task, then what happened and the link.
     */
    private function text($event_name, array $event_data)
    {
        if ($event_name === TaskModel::EVENT_OVERDUE) {
            $tasks = array_map(static function (array $task) {
                return '#'.$task['id'].' '.$task['title'];
            }, $event_data['tasks']);

            return [$this->notificationModel->getTitleWithoutAuthor($event_name, $event_data), implode('; ', $tasks)];
        }

        $task = $event_data['task'];
        $project = $this->projectModel->getById($task['project_id']);
        $what = $this->userSession->isLogged()
            ? $this->notificationModel->getTitleWithAuthor($this->helper->user->getFullname(), $event_name, $event_data)
            : $this->notificationModel->getTitleWithoutAuthor($event_name, $event_data);
        $more = $event_data['comment']['comment'] ?? $event_data['subtask']['title'] ?? $event_data['file']['name'] ?? '';
        $details = $this->line($what, 250).($more === '' ? '' : ': '.$this->line($more, 300));

        if ($this->configModel->get('application_url') !== '') {
            $details .= ' '.$this->helper->url->to('TaskViewController', 'show', ['task_id' => $task['id'], 'project_id' => $task['project_id']], '', true);
        }

        return [$project['name'].': '.$task['title'], $details];
    }

    /**
     * One line: WhatsApp refuses a template variable with a line break in it.
     */
    private function line($text, $most)
    {
        $text = trim(preg_replace('/\s+/u', ' ', $text));

        return mb_strlen($text) > $most ? rtrim(mb_substr($text, 0, $most - 1)).'…' : $text;
    }

    private function digits($phone)
    {
        return preg_replace('/^00/', '', preg_replace('/\D+/', '', (string) $phone));
    }

    private function key()
    {
        return trim(defined('WHATSAPP_ARABYBOT_KEY') ? WHATSAPP_ARABYBOT_KEY : $this->configModel->get('whatsapp_key', ''));
    }

    private function address()
    {
        return defined('WHATSAPP_ARABYBOT_API') ? WHATSAPP_ARABYBOT_API : self::API;
    }
}
