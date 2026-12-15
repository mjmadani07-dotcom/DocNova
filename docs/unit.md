# تألیف و بازبینی یک واحد

پس از bind یک بار `init RUN` و سپس `status RUN` را اجرا کنید. فقط شناسهٔ واحد جاری را جای UID بگذارید.

```sh
python -m docnova prepare RUN --unit UID
python -m docnova prepare-review RUN --unit UID --draft PATH
python -m docnova review RUN --unit UID --draft PATH --report JSON --reviewer REVIEWER
python -m docnova status RUN
```

بعد از prepare بستهٔ همان تلاش در harness-work/UID را بخوانید. PATH فایل Markdown خصوصی همان واحد است. شواهد را با مراجع اصلی کنترل کنید. محتوای درست نسخهٔ مبنا را حفظ و شکاف‌های فنی را در متن اصلی رفع کنید. تبیین علمی، مثال صنعتی با داده و راه‌حل، تمرین با راهنما و تمرین مستقل بنویسید. حجم هدف تابع نیاز آموزشی است. برای جزئیات نگارش فقط بخش لازم [راهنمای فنی](../plugins/docforge/skills/competency-training/references/production-v2.1/Markdown-Booklet-Technical-Guide-v1.1.md) را بخوانید.

بعد از prepare-review، بازبین مستقل review-prompt.txt همان تلاش و شواهد را می‌سنجد. گزارش JSON باید نام واقعی author اجرا و شواهد هر الزام، ادعا، منبع، آموزش، تمرین و تصمیم تصویری را مطابق درخواست همان بسته داشته باشد. فقط نقل عین متن با شمارهٔ سطر و نشانی معتبر پذیرفتنی است. کاربرد صنعتی باید در متن واحد قابل تشخیص باشد. هر تعارض مهم را گزارش کنید. شناسهٔ متفاوت به تنهایی استقلال بازبین را اثبات نمی‌کند.

در revise یافته‌ها را برطرف و تلاش تازه را آماده کنید. در resolve علت توقف را بررسی کنید و در صورت اصلاح ورودی‌ها اجرای تازه بسازید. needs_expert اجازهٔ ورود به بررسی یکپارچه است. پذیرش تخصصی با صاحب صلاحیت می‌ماند.
