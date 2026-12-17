"""Transactional email HTML/text rendered from the Tallymint Email Design V1."""
from dataclasses import dataclass
from html import escape
from urllib.parse import urlsplit


@dataclass(frozen=True)
class EmailContent:
    subject: str
    text: str
    html: str


def _clean(value):
    return str(value or '').replace('\r', ' ').replace('\n', ' ').strip()


def _esc(value):
    return escape(_clean(value), quote=True)


def _url(value):
    url = _clean(value)
    parsed = urlsplit(url)
    return url if parsed.scheme in ('http', 'https') and parsed.netloc and not any(ch.isspace() for ch in url) else ''


def _app_link(origin, path='/app'):
    base = _url(origin).rstrip('/')
    return base + path if base else ''


def _layout(*, subject, preheader, category, heading, recipient, paragraphs, note,
            details=(), code='', action_label='', action_url='', origin=''):
    name = _clean(recipient)
    greeting = f'你好，{name}！' if name else '你好！'
    action_url = _url(action_url)
    origin = _url(origin).rstrip('/')
    blocks = []
    for paragraph in paragraphs:
        blocks.append('<p style="font-size:15px;line-height:1.8;margin:0 0 12px;color:#304b41">' + _esc(paragraph) + '</p>')
    text = [heading, '', greeting, '']
    text.extend(_clean(paragraph) for paragraph in paragraphs)
    if details:
        rows = ''.join(
            '<tr><td style="padding:12px 14px;font-size:13px;color:#50665d;border-bottom:1px solid #dce8e2">' + _esc(label) + '</td>'
            '<td align="right" style="padding:12px 14px;font-size:14px;color:#203e34;font-weight:600;border-bottom:1px solid #dce8e2">' + _esc(value) + '</td></tr>'
            for label, value in details)
        blocks.append('<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#f2f7f5;border-radius:10px;border:1px solid #dce8e2">' + rows + '</table>')
        text.extend(['', *(f'{_clean(label)}：{_clean(value)}' for label, value in details)])
    if code:
        blocks.append('<table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background:#edf6f2;border:1px solid #d6e8df;border-radius:12px;margin-top:16px"><tr><td align="center" style="padding:23px 10px;color:#08785D"><div style="font-size:12px;color:#486259">你的電郵驗證碼</div><div style="font-size:32px;letter-spacing:4px;font-weight:700;line-height:1.5">' + _esc(code) + '</div><div style="font-size:13px;color:#486259">10 分鐘內有效</div></td></tr></table>')
        text.extend(['', '驗證碼：' + _clean(code)])
    if action_url and action_label:
        blocks.append('<table role="presentation" cellspacing="0" cellpadding="0" style="margin-top:22px;width:100%"><tr><td align="center" bgcolor="#08785D" style="border-radius:9px"><a href="' + escape(action_url, quote=True) + '" style="display:block;padding:15px 18px;font-size:15px;font-weight:700;color:#ffffff;text-decoration:none;border:1px solid #08785D;border-radius:9px">' + _esc(action_label) + ' &nbsp;›</a></td></tr></table>')
        text.extend(['', _clean(action_label) + '：', action_url])
    text.extend(['', _clean(note), '', 'Tallymint 團隊'])
    footer = '專為香港小店而設'
    if origin:
        footer += '<br><a href="' + escape(origin + '/privacy', quote=True) + '" style="color:#536b61;text-decoration:none">私隱政策</a> · <a href="' + escape(origin + '/terms', quote=True) + '" style="color:#536b61;text-decoration:none">使用條款</a>'
    footer += '<br>© 2026 Tallymint'
    html = (
        '<!doctype html><html lang="zh-HK"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>' + _esc(subject) + '</title><style>@media only screen and (max-width:480px){.pad{padding:24px 20px!important}.heading{font-size:25px!important}.outer{padding:14px 8px!important}}</style></head>'
        '<body style="margin:0;padding:0;background:#f1f5f3;font-family:-apple-system,BlinkMacSystemFont,\'Segoe UI\',\'PingFang HK\',\'Microsoft JhengHei\',Arial,sans-serif;color:#233d34">'
        '<div style="display:none;max-height:0;overflow:hidden;opacity:0">' + _esc(preheader) + '</div>'
        '<table role="presentation" width="100%" cellspacing="0" cellpadding="0" bgcolor="#f1f5f3"><tr><td align="center" class="outer" style="padding:28px 12px">'
        '<table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="max-width:560px">'
        '<tr><td align="center" style="padding:8px 0 22px;font-size:27px;font-weight:800;letter-spacing:-1px;color:#08785D">Tallymint<span style="color:#4d9b83">.</span><div style="font-size:12px;font-weight:400;letter-spacing:1px;color:#60766c;padding-top:4px">香港 IG 小店管家</div></td></tr>'
        '<tr><td class="pad" bgcolor="#ffffff" style="padding:34px;border-radius:16px;border:1px solid #dce8e2">'
        '<div style="font-size:12px;color:#08785D;font-weight:700;letter-spacing:1px;margin-bottom:14px">' + _esc(category) + '</div>'
        '<h1 class="heading" style="font-size:30px;line-height:1.35;letter-spacing:-.6px;color:#183a30;margin:0 0 22px">' + _esc(heading) + '</h1>'
        '<p style="font-size:15px;line-height:1.8;margin:0 0 12px;color:#304b41">' + _esc(greeting) + '</p>'
        + ''.join(blocks) +
        '<div style="border-top:1px solid #e2ebe6;margin-top:26px;padding-top:20px;font-size:13px;line-height:1.8;color:#536b61">' + _esc(note) + '</div>'
        '<p style="font-size:14px;font-weight:600;color:#294b3f;margin:20px 0 0">Tallymint 團隊</p></td></tr>'
        '<tr><td align="center" style="padding:22px 14px 6px;color:#536b61;font-size:12px;line-height:1.8">' + footer + '</td></tr>'
        '</table></td></tr></table></body></html>'
    )
    return EmailContent(subject=_clean(subject), text='\n'.join(text), html=html)


def verification(link, recipient='', origin=''):
    return _layout(
        subject='驗證你的 Tallymint 店舖電郵', preheader='請驗證你的 Tallymint 電郵地址',
        category='帳戶安全', heading='歡迎加入 Tallymint', recipient=recipient,
        paragraphs=('只差一步，就可以開始管理你的店舖。請確認這是你的電郵地址。',),
        note='此連結 24 小時內有效。如非你本人註冊，請忽略此電郵。',
        details=(('有效時間', '24 小時內'),), action_label='驗證電郵地址', action_url=link, origin=origin,
    )


def password_reset(code, recipient='', origin=''):
    return _layout(
        subject='重設你的 Tallymint 密碼', preheader='你的 Tallymint 密碼重設驗證碼',
        category='帳戶安全', heading='重設你的密碼', recipient=recipient,
        paragraphs=('我們收到密碼重設要求。請在 Tallymint 輸入以下 8 位數字驗證碼，有效時間為 10 分鐘。',),
        note='如已啟用雙重認證，驗證電郵後仍須完成該步驟。如非本人要求，請忽略此電郵。',
        code=code, origin=origin,
    )


def email_change(link, recipient='', origin=''):
    return _layout(
        subject='確認你的 Tallymint 新登入電郵', preheader='請確認你的 Tallymint 新登入電郵',
        category='帳戶安全', heading='確認新的登入電郵', recipient=recipient,
        paragraphs=('我們收到更改登入電郵的要求。確認前，舊登入電郵仍然有效。',),
        note='此連結 24 小時內有效。如非本人要求，請忽略此電郵。',
        details=(('有效時間', '24 小時內'),), action_label='確認新電郵地址', action_url=link, origin=origin,
    )


def email_changed(recipient='', origin=''):
    return _layout(
        subject='Tallymint 登入電郵已更改', preheader='你的 Tallymint 登入電郵已更改',
        category='帳戶安全', heading='登入電郵已更改', recipient=recipient,
        paragraphs=('你的 Tallymint 登入電郵已更改。由現在起，請使用新登入電郵登入。',),
        note='如非你本人操作，請立即聯絡 Tallymint 支援，並檢查帳戶安全。我們不會在通知中展示完整電郵地址。',
        action_label='前往登入', action_url=(_url(origin).rstrip('/') + '/app') if _url(origin) else '', origin=origin,
    )


def welcome(recipient='', origin=''):
    return _layout(
        subject='歡迎使用 Tallymint', preheader='你的 Tallymint 店舖已準備好',
        category='開店第一步', heading='你的小店，由此開始。', recipient=recipient,
        paragraphs=('你的電郵已完成驗證。由貨品、庫存到訂單，讓每天的營運更簡單。',),
        details=(('01', '新增貨品及規格'), ('02', '設定庫存'), ('03', '試開第一張單')),
        action_label='開始設定店舖', action_url=_app_link(origin),
        note='建議先新增第一件貨品，再試開第一張單。', origin=origin,
    )


def password_changed(recipient='', origin=''):
    return _layout(
        subject='你的 Tallymint 密碼已更新', preheader='你的 Tallymint 密碼已更新',
        category='帳戶安全', heading='你的密碼已更新', recipient=recipient,
        paragraphs=('你的 Tallymint 帳戶密碼已成功更改。',),
        note='如非你本人操作，請立即聯絡 Tallymint 支援，並檢查帳戶安全。',
        action_label='前往登入', action_url=_app_link(origin), origin=origin,
    )


def mfa_changed(change, at_hkt, recipient='', origin=''):
    return _layout(
        subject='Tallymint 雙重認證設定已更新', preheader='你的 Tallymint 雙重認證設定已更新',
        category='帳戶安全', heading='雙重認證設定已更新', recipient=recipient,
        paragraphs=('你的帳戶雙重認證設定已變更。請確認以下資料是否正確。',),
        details=(('變更項目', change), ('時間', at_hkt)),
        note='如非本人操作，請立即聯絡 Tallymint 支援。請勿向任何人提供認證碼或復原碼。',
        action_label='查看帳戶安全', action_url=_app_link(origin), origin=origin,
    )


def trial_expiring(until, days_left, recipient='', origin=''):
    return _layout(
        subject='你的 Tallymint 免費試用即將結束', preheader='你的 Tallymint 免費試用即將結束',
        category='試用及訂閱', heading='你的免費試用即將結束', recipient=recipient,
        paragraphs=('多謝你試用 Tallymint。你可以在店舖設定查看試用期限及可用方案。',),
        details=(('試用期限', until), ('剩餘時間', days_left)),
        note='試用期按帳戶實際期限計算；此電郵不代表已收費。',
        action_label='查看試用及方案', action_url=_app_link(origin), origin=origin,
    )


def subscription_activated(plan_name, status, effective_date, recipient='', origin=''):
    return _layout(
        subject='你的 Tallymint 訂閱已生效', preheader='你的 Tallymint 訂閱已生效',
        category='試用及訂閱', heading='你的訂閱已生效', recipient=recipient,
        paragraphs=('多謝你支持 Tallymint。你的訂閱權益已生效，詳情如下。',),
        details=(('方案', plan_name), ('狀態', status), ('生效日期', effective_date)),
        note='如有疑問，請聯絡 Tallymint 支援。',
        action_label='查看我的訂閱', action_url=_app_link(origin), origin=origin,
    )


def subscription_expiring(until, status, recipient='', origin=''):
    return _layout(
        subject='你的 Tallymint 訂閱即將到期', preheader='你的 Tallymint 訂閱即將到期',
        category='試用及訂閱', heading='你的訂閱即將到期', recipient=recipient,
        paragraphs=('你的現有訂閱快將到期。你可以查看帳戶權益及續訂選項。',),
        details=(('到期時間', until), ('狀態', status)),
        note='到期後的權益以正式方案條款及帳戶狀態為準。',
        action_label='查看續訂選項', action_url=_app_link(origin), origin=origin,
    )


def payment_receipt(reference, amount, paid_date, status, recipient='', origin=''):
    return _layout(
        subject='Tallymint 付款紀錄', preheader='你的 Tallymint 付款紀錄',
        category='付款紀錄', heading='已收到你的付款', recipient=recipient,
        paragraphs=('以下是你的 Tallymint 付款紀錄，請保留作日後參考。',),
        details=(('交易編號', reference), ('付款金額', amount), ('付款日期', paid_date), ('付款狀態', status)),
        note='此電郵根據已核准付款記錄發出；如資料有疑問，請盡快聯絡 Tallymint 支援。',
        action_label='查看付款紀錄', action_url=_app_link(origin), origin=origin,
    )


def product_update(items, recipient='', origin=''):
    return _layout(
        subject='Tallymint 產品更新', preheader='Tallymint 產品更新',
        category='產品消息', heading='小店營運，更簡單一步。', recipient=recipient,
        paragraphs=('以下是今期 Tallymint 更新重點。',),
        details=tuple((f'{index:02d}', item) for index, item in enumerate(items, 1)),
        note='你收到此電郵，因為你已在店舖設定開啟「新功能及產品更新」通知。可隨時在店舖設定更改偏好。',
        action_label='查看更新詳情', action_url=_app_link(origin), origin=origin,
    )


def promotion(code, summary, valid_until, recipient='', origin=''):
    return _layout(
        subject='Tallymint 優惠消息', preheader='Tallymint 優惠消息',
        category='優惠及推廣', heading='為你的小店，預留一份驚喜。', recipient=recipient,
        paragraphs=('以下是已核准的 Tallymint 優惠內容。',),
        details=(('優惠碼', code), ('優惠內容', summary), ('有效期', valid_until)),
        note='你收到此電郵，因為你已在店舖設定開啟「優惠及推廣」通知。可隨時在店舖設定更改偏好。',
        action_label='查看活動詳情', action_url=_app_link(origin), origin=origin,
    )
