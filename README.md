# Endz-Music-Research

## song-compare — השוואת מילות שירים

כלי בעברית שמשווה בין מילות שני שירים (עברית, אנגלית או שילוב):

- ניתוח כל שיר בנפרד: נושאים רחבים (געגוע, פרידה, תקווה…) ודימויים מוחשיים (דלת, כיסא, אור שנשאר דולק…).
- מילון ביטויים דו־לשוני, נרמול ניקוד, אותיות שימוש והטיות, וקריאה לפי הקשר (למשל „השארתי לך אור” ↔ "I still set the table for two").
- אחוז דמיון תמטי עם הסבר, או „אין מספיק ראיות” כשאין בסיס לחישוב.
- טבלת מוטיבים משותפים עם שורה אמיתית מכל שיר, מה ייחודי לכל שיר, ועד 3 הצעות לשיפור.
- סימון בטקסט: נושאים ומוטיבים, חרוזים ומילים זהות.
- ארכיון השוואות (במסד הנתונים של הארטיפקט כשזמין, אחרת בדפדפן).
- העמקה אופציונלית בעזרת Claude כשהעמוד רץ כארטיפקט; כל ציטוט שחוזר נבדק מול השיר.

### הרצה

פותחים את `song-compare/index.html` בדפדפן. אין תלויות.

### צפייה בדפדפן (GitHub Pages)

האתר: https://leonavit.github.io/Endz-Music-Research/

GitHub Pages מוגש מהענף `gh-pages`. הקובץ `.github/workflows/pages.yml` מעדכן אותו אוטומטית מ-`song-compare/index.html` בכל דחיפה ל-`main`.

ב-GitHub Pages הכלי פועל עם המנוע המקומי והארכיון נשמר בדפדפן. ההעמקה בעזרת Claude והארכיון המשותף פועלים רק בגרסת הארטיפקט.

### ארכיון ב-Firebase

באתר ב-GitHub Pages הארכיון נשמר ב-Firestore (פרויקט `endz-music-manager`):
- **בלי התחברות – ארכיון משותף** (`public_comparisons`): כל מבקר רואה, מוסיף ומוחק. מתאים לסביבת בדיקות.
- **עם התחברות Google – ארכיון פרטי** (`users/{uid}/comparisons`): כל משתמש רואה רק את שלו.

כללי האבטחה ב-`firebase/firestore.rules` – יש להדביק אותם ב-Firebase Console ← Firestore ← Rules.
ערכי `firebaseConfig` בקוד הם מזהים ציבוריים. בתוך Claude העמוד ממשיך להשתמש בארכיון של חשבון Claude.

### בוט רעיונות

כפתור עגול צף בפינה פותח חלון צ'ט לאיסוף הצעות לייעול. הבוט לא מנתח – הוא רק מאשר ושומר.
הרעיונות נשמרים ב-Firestore באוסף `suggestions` (משותף לכולם), בתוך Claude – בארכיון של העמוד, ובלי חיבור – בדפדפן.
כפתור "העתק" מעתיק את כל הרעיונות כרשימה ממוספרת.

### בדיקות

```bash
pip install playwright && playwright install chromium
python3 song-compare/tests/run_tests.py
python3 song-compare/tests/archive_fallback_test.py
python3 song-compare/tests/firebase_mock_test.py
python3 song-compare/tests/bot_test.py
# או עם Chrome מקומי:
CHROME_PATH=/usr/bin/google-chrome python3 song-compare/tests/run_tests.py
```

הבדיקות מריצות דרך הממשק חמישה זוגות שירי בדיקה מקוריים, ובודקות שכל ציטוט מופיע בשיר שאליו שויך, שזוג קרוב במשמעות מקבל ציון גבוה מזוג בנושאים שונים, ואת מצבי השגיאה, הסימונים והארכיון.
