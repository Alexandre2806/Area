import 'dart:io';

import 'package:area_spike/ping.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

void main() {
  test('ok quand le serveur répond {"status":"ok"}', () async {
    Uri? called;
    final client = MockClient((request) async {
      called = request.url;
      return http.Response('{"status":"ok"}', 200);
    });
    expect(await checkServer('http://10.0.2.2:8080/ ', client: client), PingResult.ok);
    expect(called.toString(), 'http://10.0.2.2:8080/ping');
  });

  test('refuse une adresse sans http:// ni https://', () async {
    final client = MockClient((_) => throw StateError('ne doit pas être appelé'));
    expect(await checkServer('10.0.2.2:8080', client: client), PingResult.invalidUrl);
  });

  test('réponse inattendue si le corps ou le code ne vont pas', () async {
    final html = MockClient((_) async => http.Response('<html>', 200));
    final error = MockClient((_) async => http.Response('{"status":"ok"}', 500));
    expect(await checkServer('http://localhost:8080', client: html), PingResult.unexpected);
    expect(await checkServer('http://localhost:8080', client: error), PingResult.unexpected);
  });

  test('serveur injoignable si la connexion échoue', () async {
    final client = MockClient((_) => throw const SocketException('refused'));
    expect(await checkServer('http://localhost:1', client: client), PingResult.unreachable);
  });
}
