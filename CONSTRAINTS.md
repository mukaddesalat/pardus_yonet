# Proje Kalite Sözleşmesi (Constraints)

Bu belge, `constraint-driven-development` yaklaşımı uyarınca projenin kalite standartlarını ve kurallarını belirler.

## 1. Otomatik Denetimler
Aşağıdaki komutlar başarıyla çalışmak zorundadır:
- `pytest`
- `python araclar/belirtec_css.py --denetle`
- `python araclar/onizleme_yap.py --denetle`
- CI güvenlik kapıları (`gitleaks`, `semgrep`, `trivy`) `continue-on-error: true` KULLANAMAZ.

## 2. Yasaklı Desenler (Prohibited Patterns)
- Arka uç API çağrısı olmayan sahte/placebo arayüz butonları.
- `ssh_araclari.komut()` fonksiyonuna `list[str]` yerine `str` geçirilmesi.
- Üretilen kök kabuk betiklerinde (root shell scripts) kaçışsız (unescaped) enterpolasyon.
- Toplu `GROUP BY` / `executemany` kullanılabilecek durumlarda N+1 SQLite sorgu döngüleri.
- Gerekçelendirilmemiş yeni `@ts-ignore` / `# noqa` / `pytest.mark.skip` baskılamaları (suppressions).

## 3. Graphify Disiplini
- `graphify-out/` dizini `.graphifyignore` ile temiz tutulmalıdır.
- Kod düzenlemelerinden sonra mutlaka `graphify update .` çalıştırılmalıdır.
