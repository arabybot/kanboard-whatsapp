<h3><i class="fa fa-whatsapp fa-fw"></i>WhatsApp</h3>
<div class="panel">
    <?= $this->form->label(t('WhatsApp numbers that get every notification of this project'), 'whatsapp_phones') ?>
    <?= $this->form->text('whatsapp_phones', $values, [], ['placeholder="201001234567, 966501234567"', 'dir="ltr"']) ?>

    <p class="form-help"><?= t('With the country code and commas between them, up to ten. Then open Notifications and tick WhatsApp.') ?></p>

    <div class="form-actions">
        <input type="submit" value="<?= t('Save') ?>" class="btn btn-blue">
    </div>
</div>
