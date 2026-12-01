import 'dart:convert';

import 'package:http/http.dart' as http;

/// Résultat du test de connexion, affiché tel quel à l'écran.
enum PingResult {
  ok('Connecté au serveur'),
  invalidUrl('Adresse invalide : elle doit commencer par http:// ou https://'),
  unexpected('Réponse inattendue du serveur'),
  unreachable('Serveur injoignable');

  const PingResult(this.message);
  final String message;
}

/// Appelle GET <adresse>/ping. Le client HTTP est passé en paramètre pour être remplacé dans les tests.
Future<PingResult> checkServer(String address, {http.Client? client}) async {
  final base = address.trim().replaceAll(RegExp(r'/+$'), '');
  if (!base.startsWith('http://') && !base.startsWith('https://')) {
    return PingResult.invalidUrl;
  }
  final c = client ?? http.Client();
  try {
    final response = await c.get(Uri.parse('$base/ping')).timeout(const Duration(seconds: 5));
    if (response.statusCode != 200) return PingResult.unexpected;
    final body = jsonDecode(response.body);
    return body is Map && body['status'] == 'ok' ? PingResult.ok : PingResult.unexpected;
  } on FormatException {
    return PingResult.unexpected;
  } catch (_) {
    return PingResult.unreachable;
  } finally {
    if (client == null) c.close();
  }
}
