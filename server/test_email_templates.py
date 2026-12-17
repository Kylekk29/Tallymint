import unittest

import email_templates


class EmailTemplateTests(unittest.TestCase):
    origin = 'https://tallymint.shop'

    def all_messages(self):
        return {
            'verify': email_templates.verification('https://tallymint.shop/app#verify=verify-token', '商戶', self.origin),
            'welcome': email_templates.welcome('商戶', self.origin),
            'reset': email_templates.password_reset('01234567', '商戶', self.origin),
            'password-changed': email_templates.password_changed('商戶', self.origin),
            'email-change': email_templates.email_change('https://tallymint.shop/app#verify=change-token', '商戶', self.origin),
            'mfa-changed': email_templates.mfa_changed('雙重認證已啟用', '2026-12-17 20:00 HKT', '商戶', self.origin),
            'trial': email_templates.trial_expiring('2026-12-24 23:59 HKT', '7 日', '商戶', self.origin),
            'subscription': email_templates.subscription_activated('Tallymint Pro', '已生效', '2026-12-17', '商戶', self.origin),
            'expiry': email_templates.subscription_expiring('2026-12-24 23:59 HKT', '即將到期', '商戶', self.origin),
            'receipt': email_templates.payment_receipt('TM-20261217-001', 'HK$68.00', '2026-12-17', '已核准', '商戶', self.origin),
            'update': email_templates.product_update(('今日待跟進', '開店指引', '快速貨品搜尋'), '商戶', self.origin),
            'promo': email_templates.promotion('TMFEST', '首月九折', '2026-12-31', '商戶', self.origin),
        }

    def assertNoPreviewCopy(self, message):
        for term in ('設計測試', '示例', '測試按鈕', 'example.invalid', '4821 9653', 'DEMO-'):
            self.assertNotIn(term, message.html + message.text)

    def test_verification_uses_real_link_and_escapes_owner(self):
        link = 'https://tallymint.shop/app#verify=real_token_123'
        message = email_templates.verification(link, '<b>商戶</b>', self.origin)
        self.assertEqual(message.subject, '驗證你的 Tallymint 店舖電郵')
        self.assertIn(link, message.text)
        self.assertIn('href="' + link + '"', message.html)
        self.assertIn('&lt;b&gt;商戶&lt;/b&gt;', message.html)
        self.assertNotIn('<b>商戶</b>', message.html)
        self.assertIn('24 小時', message.text)
        self.assertIn('https://tallymint.shop/privacy', message.html)
        self.assertIn('https://tallymint.shop/terms', message.html)
        self.assertNoPreviewCopy(message)

    def test_reset_code_is_dynamic_and_keeps_conditional_mfa_note(self):
        message = email_templates.password_reset('01234567', '商戶', self.origin)
        self.assertEqual(message.subject, '重設你的 Tallymint 密碼')
        self.assertIn('驗證碼：01234567', message.text)
        self.assertIn('>01234567<', message.html)
        self.assertIn('10 分鐘', message.text)
        self.assertIn('雙重認證', message.text)
        self.assertNotIn('<script', message.html)
        self.assertNoPreviewCopy(message)

    def test_email_change_and_old_address_notice_are_distinct(self):
        link = 'https://tallymint.shop/app#verify=change_token_456'
        change = email_templates.email_change(link, '商戶', self.origin)
        self.assertIn('確認前，舊登入電郵仍然有效', change.text)
        self.assertIn(link, change.html)
        notice = email_templates.email_changed('商戶', self.origin)
        self.assertIn('登入電郵已更改', notice.text)
        self.assertIn('https://tallymint.shop/app', notice.html)
        self.assertNotIn('#verify=', notice.html)
        self.assertNotIn('old@example.com', notice.text + notice.html)
        self.assertNotIn('new@example.com', notice.text + notice.html)
        self.assertNoPreviewCopy(change)
        self.assertNoPreviewCopy(notice)

    def test_untrusted_action_url_is_not_rendered(self):
        message = email_templates.verification('javascript:alert(1)', '商戶', self.origin)
        self.assertNotIn('javascript:', message.html + message.text)

    def test_all_twelve_designs_are_present_and_clean(self):
        messages = self.all_messages()
        self.assertEqual(len(messages), 12)
        for name, message in messages.items():
            with self.subTest(name=name):
                self.assertIsInstance(message, email_templates.EmailContent)
                self.assertTrue(message.subject)
                self.assertTrue(message.html.startswith('<!doctype html>'))
                self.assertIn('Tallymint', message.text)
                self.assertIn('https://tallymint.shop/privacy', message.html)
                self.assertNoPreviewCopy(message)

    def test_every_dynamic_field_is_escaped(self):
        self.assertIn('&lt;img src=x&gt;', email_templates.payment_receipt(
            '<img src=x>', '<b>HK$1</b>', '<i>2026-12-17</i>', '<script>x</script>',
            '商戶', self.origin).html)
        self.assertNotIn('<script>x</script>', email_templates.mfa_changed(
            '<script>x</script>', '<b>now</b>', '商戶', self.origin).html)
        self.assertIn('店舖設定', email_templates.promotion('CODE', '內容', '期限', '商戶', self.origin).text)


if __name__ == '__main__':
    unittest.main()
