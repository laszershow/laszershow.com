#!/usr/bin/env bash
# One-time setup script for a fresh AWS Lightsail Ubuntu 24.04/22.04 Linux instance.
# Usage (SSH into your Lightsail instance and run):
#   bash setup_lightsail.sh
set -euo pipefail

echo "==> Updating apt packages..."
sudo apt-get update && sudo apt-get upgrade -y

echo "==> Installing Docker and Docker Compose plugin..."
if ! command -v docker >/dev/null 2>&1; then
  curl -fsSL https://get.docker.com | sudo sh
fi
sudo usermod -aG docker "$USER"

echo "==> Creating 1 GB swap file (safety margin for 1 GB RAM instance)..."
if [ ! -f /swapfile ]; then
  sudo fallocate -l 1G /swapfile
  sudo chmod 600 /swapfile
  sudo mkswap /swapfile
  sudo swapon /swapfile
  echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab >/dev/null
fi

echo "==> Configuring UFW firewall (SSH, HTTP, HTTPS only)..."
sudo ufw allow OpenSSH
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw --force enable

echo "==> Creating /opt/laszershow deployment directory..."
sudo mkdir -p /opt/laszershow
sudo chown "$USER":"$USER" /opt/laszershow

echo "==> Installing AWS CLI v2 (for nightly S3 backups if configured)..."
if ! command -v aws >/dev/null 2>&1; then
  sudo apt-get install -y unzip curl
  curl -fsSL "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o /tmp/awscliv2.zip
  unzip -q /tmp/awscliv2.zip -d /tmp
  sudo /tmp/aws/install
  rm -rf /tmp/aws /tmp/awscliv2.zip
fi

echo ""
echo "Done! Log out and back in (or run 'newgrp docker') so docker group membership takes effect."
echo "Make sure AWS Lightsail Networking Firewall also allows TCP ports 22, 80, and 443."
echo "Optional nightly backups: set BACKUP_S3_BUCKET in /opt/laszershow/.env and add to crontab:"
echo "  0 3 * * * /opt/laszershow/scripts/backup_lightsail.sh >> /var/log/laszershow_backup.log 2>&1"
