#!/bin/zsh
# Kiểm tra nhanh Blockscout còn trả lời không: Base (8453) so với Ethereum (1).
# Chỉ in mã HTTP, không in API key. Key nạp từ .env của dự án.
# Cách chạy (ở thư mục Project_2026):  zsh scripts/check_blockscout_base.sh
#   200 / 200  -> Base chạy lại được
#   503 / 200  -> key tốt, lỗi phía Blockscout Base
#   401|403 cả hai -> key có vấn đề
cd "$(dirname "$0")/.." || exit 1
set -a; source ./.env; set +a
for c in 8453 1; do
  name=$([ "$c" = 8453 ] && echo Base || echo Ethereum)
  code=$(curl -s -o /dev/null -w "%{http_code}" --max-time 30 \
    "https://api.blockscout.com/$c/api?module=block&action=eth_block_number&apikey=$BLOCKSCOUT_API_KEY")
  echo "$name ($c): HTTP $code"
done
