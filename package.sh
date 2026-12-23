#!/bin/sh
# Makes dist/WhatsApp-<version>.zip with the folder Kanboard expects.
set -e
cd "$(dirname "$0")"
version=$(sed -n "s/.*return '\([0-9.]*\)';/\1/p" Plugin.php | head -1)
rm -rf dist
mkdir -p dist/WhatsApp
cp -R Plugin.php Controller Notification Template Locale LICENSE README.md CHANGELOG.md dist/WhatsApp/
cd dist
zip -qr "WhatsApp-$version.zip" WhatsApp
rm -r WhatsApp
echo "dist/WhatsApp-$version.zip"
