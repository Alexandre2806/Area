import React, {useEffect, useState} from 'react';
import {Button, Linking, SafeAreaView, StyleSheet, Text, TextInput} from 'react-native';

import {checkServer} from './src/ping';

// Retour d'OAuth : le navigateur rouvre l'app sur area://oauth/callback?code=…
function readOauthCode(url: string | null): string | null {
  const match = url?.match(/^area:\/\/oauth\/callback\?(?:.*&)?code=([^&]+)/);
  return match ? decodeURIComponent(match[1]) : null;
}

export default function App() {
  const [address, setAddress] = useState('http://10.0.2.2:8080');
  const [status, setStatus] = useState('');
  const [oauthCode, setOauthCode] = useState<string | null>(null);

  useEffect(() => {
    Linking.getInitialURL().then(url => setOauthCode(code => readOauthCode(url) ?? code));
    const sub = Linking.addEventListener('url', ({url}) => setOauthCode(code => readOauthCode(url) ?? code));
    return () => sub.remove();
  }, []);

  const test = async () => {
    setStatus('Test en cours…');
    setStatus(await checkServer(address));
  };

  return (
    <SafeAreaView style={styles.screen}>
      <Text style={styles.title}>AREA spike</Text>
      {/* accessibilityLabel : lu par TalkBack. */}
      <TextInput
        style={styles.input}
        value={address}
        onChangeText={setAddress}
        accessibilityLabel="Adresse du serveur"
        autoCapitalize="none"
        keyboardType="url"
      />
      <Button title="Tester la connexion" onPress={test} />
      {/* accessibilityLiveRegion : TalkBack annonce le résultat dès qu'il change. */}
      <Text accessibilityLiveRegion="polite">{status}</Text>
      {oauthCode && <Text>Code OAuth reçu : {oauthCode}</Text>}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  screen: {flex: 1, padding: 24, gap: 16},
  title: {fontSize: 24},
  input: {borderWidth: 1, borderRadius: 4, padding: 8},
});
