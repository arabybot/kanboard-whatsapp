<h3><i class="fa fa-whatsapp fa-fw"></i>WhatsApp</h3>
<div class="panel">
    <?= $this->form->label(t('Your WhatsApp number, with the country code'), 'whatsapp_phone') ?>
    <?= $this->form->text('whatsapp_phone', $values, [], ['placeholder="201001234567"', 'inputmode="tel"', 'dir="ltr"']) ?>

    <p class="form-help"><?= t('Then open Notifications and tick WhatsApp.') ?></p>

    <div class="form-actions">
        <input type="submit" value="<?= t('Save') ?>" class="btn btn-blue">
    </div>
</div>
