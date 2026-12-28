from datetime import datetime, timezone, timedelta
from html import escape
from pathlib import Path
import json

from verify import number, verify

# Releases predating signed notes. Dates are in Vietnam time.
ARCHIVE = {
    'v2.5.0-preview.17': ('2026-12-28', [
        'Kiểm tra phiên bản khi mở ứng dụng và mỗi 6 giờ. Bạn có thể tắt kiểm tra tự động ở khay hệ thống.',
        'Chọn Cập nhật ngay để tải bộ cài. Ứng dụng kiểm tra chữ ký và mã SHA-256 trước khi mở tệp.']),
    'v2.4.0-preview.16': ('2026-12-28', [
        'Tự động kiểm thử, quét virus và kiểm tra tệp tải về trước khi đưa phiên bản mới lên trang tải.']),
    'v2.4.0-preview.1': ('2026-12-28', [
        'Thêm nút bật/tắt bảo vệ, ghi nhớ lựa chọn sau khi khởi động lại và tạo biểu tượng trên Desktop.',
        'Khi phát hiện USB lạ, máy ngắt mạng và khóa màn hình một lần cho cùng kết nối. Rút hết thiết bị lạ để khôi phục mạng.',
        'Sau khi mở khóa, bạn có thể giữ chặn, cho phép ổ hợp lệ hoặc chỉ khôi phục mạng.']),
    'v2.3.0-preview.1': ('2026-12-25', [
        'Chuyển sang hoạt động ngoại tuyến, bỏ kiểm tra cập nhật qua mạng và giảm tần suất kiểm tra khi máy rảnh.']),
    'v2.2.0-preview.1': ('2026-12-25', [
        'Bổ sung kiểm tra bản mới và xác minh bộ cài khi nâng cấp trên máy.']),
    'v2.1.0-preview.1': ('2026-12-25', [
        'Hỗ trợ Windows Home và theo dõi điện thoại kết nối qua USB ở chế độ truyền tệp.']),
    'v2.0.0-preview.1': ('2026-12-24', [
        'Ra mắt ứng dụng Windows chạy ngầm, danh sách USB tin cậy và khóa màn hình khi phát hiện ổ lạ.',
        'Tích hợp .NET trong bộ cài để có thể cài đặt ngoại tuyến.'])
}


def update_history(public, latest, download):
    cache = Path('notes.json')
    saved = json.loads(cache.read_text()) if cache.exists() else {}
    entries = dict(ARCHIVE)
    for tag, row in public.items():
        if tag in ARCHIVE:
            continue
        if tag == latest['Tag']:
            saved[tag] = latest
        elif tag not in saved:
            saved[tag] = json.loads(download(tag))
    for tag, data in saved.items():
        if tag not in public:
            continue
        meta = verify(tag, json.dumps(data, ensure_ascii=False).encode())
        asset = next(a for a in public[tag]['assets'] if a['name'] == 'Setup.exe')
        if asset['digest'] != 'sha256:' + meta['Sha256']:
            raise ValueError('Incorrect release digest')
        date = datetime.fromisoformat(public[tag]['published_at'].replace('Z','+00:00'))
        entries[tag] = (date.astimezone(timezone(timedelta(hours=7))).date().isoformat(),
                        meta['Notes'].split('\n'))
    cache.write_text(json.dumps(saved, ensure_ascii=False, indent=2, sort_keys=True)+'\n')
    return render(entries)


def render(entries):
    rows = []
    for i, tag in enumerate(sorted(entries, key=number, reverse=True)):
        date, notes = entries[tag]
        version, build = tag.split('-preview.')
        badge = '<b>Mới nhất</b>' if not i else ''
        items = ''.join('<li>'+escape(note)+'</li>' for note in notes)
        rows.append(f'<details{" open" if not i else ""}><summary><strong>{version}</strong>'
                    f'<span>Thử nghiệm {build}</span>{badge}<time datetime="{date}">'
                    f'{"/".join(reversed(date.split("-")))}</time></summary><ul>{items}</ul></details>')
    return '\n'.join(rows)
