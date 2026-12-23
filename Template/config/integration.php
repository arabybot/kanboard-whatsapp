<h3><i class="fa fa-whatsapp fa-fw"></i>WhatsApp</h3>
<div class="panel">
    <?php if (defined('WHATSAPP_ARABYBOT_KEY')): ?>
        <p><?= t('The ArabyBot key is read from config.php.') ?></p>
    <?php else: ?>
        <?= $this->form->label(t('ArabyBot key'), 'whatsapp_key') ?>
        <?= $this->form->password('whatsapp_key', $values, [], ['autocomplete="new-password"', 'placeholder="abk_…"']) ?>
    <?php endif ?>

    <?= $this->form->label(t('Template name'), 'whatsapp_template') ?>
    <?= $this->form->text('whatsapp_template', $values, [], ['placeholder="kanboard_task"']) ?>

    <?= $this->form->label(t('Template language'), 'whatsapp_language') ?>
    <?= $this->form->text('whatsapp_language', $values, [], ['placeholder="en"']) ?>

    <?= $this->form->label(t('Send from (only if your account has more than one number)'), 'whatsapp_from') ?>
    <?= $this->form->text('whatsapp_from', $values) ?>

    <p class="form-help"><a href="https://github.com/arabybot/kanboard-whatsapp#set-it-up" target="_blank" rel="noopener"><?= t('How to set it up') ?></a></p>

    <div class="form-actions">
        <input type="submit" value="<?= t('Save') ?>" class="btn btn-blue">
        <?= $this->url->link(t('Send a test to my number'), 'WhatsAppController', 'test', ['plugin' => 'WhatsApp'], true, 'btn') ?>
    </div>
</div>
