import 'package:flutter/material.dart';

import 'ping.dart';

void main() => runApp(const SpikeApp());

class SpikeApp extends StatelessWidget {
  const SpikeApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'AREA spike',
      // Retour d'OAuth : Flutter transmet area://oauth/callback?code=… comme la route "/callback?code=…".
      onGenerateRoute: (settings) {
        final uri = Uri.parse(settings.name ?? '/');
        final code = uri.path == '/callback' ? uri.queryParameters['code'] : null;
        return MaterialPageRoute(builder: (_) => PingScreen(oauthCode: code));
      },
    );
  }
}

class PingScreen extends StatefulWidget {
  const PingScreen({super.key, this.oauthCode});
  final String? oauthCode;

  @override
  State<PingScreen> createState() => _PingScreenState();
}

class _PingScreenState extends State<PingScreen> {
  final _address = TextEditingController(text: 'http://10.0.2.2:8080');
  String _status = '';

  Future<void> _test() async {
    setState(() => _status = 'Test en cours…');
    final result = await checkServer(_address.text);
    setState(() => _status = result.message);
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('AREA spike')),
      body: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // Le libellé du champ est lu par TalkBack.
            TextField(
              controller: _address,
              decoration: const InputDecoration(labelText: 'Adresse du serveur'),
              keyboardType: TextInputType.url,
            ),
            const SizedBox(height: 16),
            ElevatedButton(onPressed: _test, child: const Text('Tester la connexion')),
            const SizedBox(height: 16),
            // liveRegion : TalkBack annonce le résultat dès qu'il change.
            Semantics(liveRegion: true, child: Text(_status)),
            if (widget.oauthCode != null) Text('Code OAuth reçu : ${widget.oauthCode}'),
          ],
        ),
      ),
    );
  }
}
