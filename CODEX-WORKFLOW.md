# راهنمای اجرای کتابچه

از ریشهٔ DocNova فرمان‌ها را اجرا کنید. نمونهٔ زیر را با کد، نام واقعی فایل‌ها و شناسهٔ یکتای اجرا جایگزین کنید. فهرست ورودی‌ها را فقط از پوشهٔ همان کتابچه در مخزن خصوصی بگیرید. برای کدهای ثبت‌شده در baselines.json حالت revision الزامی است. برای کتابچهٔ جدید new را انتخاب کنید.

```sh
python -m docnova doctor
python -m docnova start RUN --mode revision --code D1T1 --content ../DocNova-Content --competency "CS.docx" --assessment "AS.docx" --author AUTHOR
python -m docnova status RUN
```

هر ردیف به راهنمای همان مرحله می‌رسد. پیشوند همهٔ فرمان‌ها `python -m docnova` است. شناسهٔ RUN را در گفت‌وگوی بعدی حفظ کنید. پوشهٔ کاری خصوصی `projects/RUN` است.

| خروجی next یا کار فعلی | راهنما |
|---|---|
| standards، kb0، pd0، import، bind | [آماده‌سازی](docs/intake.md) |
| init، prepare، prepare-review، review، resolve | [تألیف و بازبینی یک واحد](docs/unit.md) |
| reconcile، assemble، render، paginate، inspect-pages، package، archive | [تطبیق و تحویل](docs/delivery.md) |

عامل مسئول اجرای مراحل، جمع‌آوری شواهد، بازبینی و رفع ایرادهای قابل حل است. فقط تعارض یا تصمیمی را به مالک ارجاع دهید که بدون نظر یا اختیار او حل نمی‌شود. برای BLOCKED علت را رفع کنید و وضعیت را دوباره بخوانید. تغییر ورودی مهرشده یا موتور مستلزم اجرای تازه است. نسخه و شواهد پیشین را حفظ کنید.
