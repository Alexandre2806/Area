"""Ajoute au manifeste Android généré : le deep link area://oauth/callback et le HTTP en clair (serveur local).

Usage : python3 patch_manifest.py <chemin/AndroidManifest.xml>
"""
import re
import sys

DEEP_LINK = """
            <!-- Retour d'OAuth : le navigateur rouvre l'app sur area://oauth/callback?code=… -->
            <intent-filter>
                <action android:name="android.intent.action.VIEW" />
                <category android:name="android.intent.category.DEFAULT" />
                <category android:name="android.intent.category.BROWSABLE" />
                <data android:scheme="area" android:host="oauth" android:path="/callback" />
            </intent-filter>
            <meta-data android:name="flutter_deeplinking_enabled" android:value="true" />"""

path = sys.argv[1]
text = open(path, encoding="utf-8").read()
if 'android:scheme="area"' in text:
    sys.exit(0)
# Deep link : juste après le premier intent-filter (celui du lanceur).
text = text.replace("</intent-filter>", "</intent-filter>" + DEEP_LINK, 1)
# HTTP en clair : Android le refuse par défaut, le spike vise un serveur local en http://.
text = re.sub(r'\s*android:usesCleartextTraffic="[^"]*"', "", text)
text = text.replace("<application", '<application android:usesCleartextTraffic="true"', 1)
open(path, "w", encoding="utf-8").write(text)
