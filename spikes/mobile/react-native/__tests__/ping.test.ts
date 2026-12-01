import {checkServer, PingResult} from '../src/ping';

const reply = (status: number, body: string) => async () => ({status, text: async () => body});

test('ok quand le serveur répond {"status":"ok"}', async () => {
  const calls: string[] = [];
  const fetchFn = async (url: string) => {
    calls.push(url);
    return {status: 200, text: async () => '{"status":"ok"}'};
  };
  expect(await checkServer('http://10.0.2.2:8080/ ', fetchFn)).toBe(PingResult.ok);
  expect(calls).toEqual(['http://10.0.2.2:8080/ping']);
});

test('refuse une adresse sans http:// ni https://', async () => {
  const fetchFn = async () => {
    throw new Error('ne doit pas être appelé');
  };
  expect(await checkServer('10.0.2.2:8080', fetchFn)).toBe(PingResult.invalidUrl);
});

test('réponse inattendue si le corps ou le code ne vont pas', async () => {
  expect(await checkServer('http://localhost:8080', reply(200, '<html>'))).toBe(PingResult.unexpected);
  expect(await checkServer('http://localhost:8080', reply(500, '{"status":"ok"}'))).toBe(PingResult.unexpected);
});

test('serveur injoignable si la connexion échoue', async () => {
  const fetchFn = async () => {
    throw new TypeError('Network request failed');
  };
  expect(await checkServer('http://localhost:1', fetchFn)).toBe(PingResult.unreachable);
});
