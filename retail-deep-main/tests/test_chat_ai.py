"""Streaming + manual tool-calling loop, tested with a fake Gemini client (no network, no SDK needed)."""
import sys
import types as T
import unittest
from types import SimpleNamespace as NS

import _path  # noqa: F401


def _install_stubs():
    class Rec:
        def __init__(self, **k):
            self.__dict__.update(k)

    types_mod = T.ModuleType('google.genai.types')

    class Part(Rec):
        @staticmethod
        def from_text(*, text):
            return Part(kind='text', text=text)

        @staticmethod
        def from_bytes(*, data, mime_type):
            return Part(kind='bytes', mime=mime_type)

        @staticmethod
        def from_function_response(*, name, response):
            return Part(kind='fn_response', name=name, response=response)

    types_mod.Part = Part
    for n in ('Content', 'GenerateContentConfig', 'AutomaticFunctionCallingConfig', 'HttpOptions'):
        setattr(types_mod, n, type(n, (Rec,), {}))
    g, ge = T.ModuleType('google'), T.ModuleType('google.genai')
    ge.types, g.genai = types_mod, ge
    sys.modules.update({'google': g, 'google.genai': ge, 'google.genai.types': types_mod})
    try:
        import pydantic  # noqa: F401
    except ImportError:
        p = T.ModuleType('pydantic')
        p.BaseModel = object
        sys.modules['pydantic'] = p


_install_stubs()
import ai as chat_ai  # noqa: E402


def text_chunk(s):
    return NS(candidates=[NS(content=NS(parts=[NS(text=s, function_call=None, thought=False)]))])


def call_chunk(*calls):
    return NS(candidates=[NS(content=NS(parts=[NS(text=None, function_call=NS(name=n, args=a), thought=False) for n, a in calls]))])


class FakeClient:
    """script: list of callables(model) -> iterable of chunks, one per generate_content_stream call."""

    def __init__(self, script):
        self.script, self.calls = list(script), []
        self.models = self

    def generate_content_stream(self, model, contents, config):
        self.calls.append(NS(model=model, contents=list(contents), config=config))
        return self.script.pop(0)(model)


def run(client, **kw):
    return list(chat_ai.stream_reply(client, kw.pop('history', []), kw.pop('text', 'hi'), **kw))


class StreamTests(unittest.TestCase):
    def setUp(self):
        chat_ai._down.clear()

    def test_tool_round_then_streamed_text(self):
        client = FakeClient([
            lambda m: iter([call_chunk(('price_basket', {'product_ids': ['P001', 'P013', 'P022']}),
                                       ('show_products', {'product_ids': ['P001', 'P013']}))]),
            lambda m: iter([text_chunk('السلة '), text_chunk('بـ 106 جنيه')]),
        ])
        ev = run(client, text='عايز باقة فطار')
        kinds = [k for k, _ in ev]
        self.assertEqual(kinds, ['status', 'text', 'text', 'done'])
        done = ev[-1][1]
        self.assertEqual(done['text'], 'السلة بـ 106 جنيه')
        self.assertAlmostEqual(done['basket']['total'], 106.15, places=2)
        self.assertEqual([c['id'] for c in done['cards']], ['P001', 'P013'])
        # round 2 sees the model's call parts and our function responses, in order
        second = client.calls[1].contents
        self.assertEqual([c.role for c in second][-2:], ['model', 'user'])
        self.assertEqual({p.name for p in second[-1].parts}, {'price_basket', 'show_products'})
        # automatic calling is off; tools are passed
        self.assertTrue(client.calls[0].config.automatic_function_calling.disable)
        self.assertEqual(len(client.calls[0].config.tools), 7)

    def test_unknown_tool_and_bad_args_do_not_crash(self):
        client = FakeClient([
            lambda m: iter([call_chunk(('nope', {}), ('price_basket', {'wrong_arg': 1}))]),
            lambda m: iter([text_chunk('تمام')]),
        ])
        ev = run(client)
        self.assertEqual(ev[-1][1]['text'], 'تمام')
        replies = client.calls[1].contents[-1].parts
        self.assertTrue(all('error' in p.response['result'] for p in replies))

    def test_falls_back_to_next_model_before_any_text(self):
        def boom(m):
            raise RuntimeError('quota')
        client = FakeClient([boom, lambda m: iter([text_chunk('ok')])])
        ev = run(client)
        self.assertEqual(ev[-1][1]['model'], chat_ai.CHAT_MODELS[1])
        self.assertEqual([c.model for c in client.calls], chat_ai.CHAT_MODELS[:2])

    def test_breaks_midway_raises_partial_reply(self):
        def half(m):
            yield text_chunk('نص الرد')
            raise RuntimeError('connection lost')
        client = FakeClient([half])
        gen = chat_ai.stream_reply(client, [], 'x')
        self.assertEqual(next(gen), ('text', 'نص الرد'))
        with self.assertRaises(chat_ai.PartialReply) as cm:
            next(gen)
        self.assertEqual(cm.exception.text, 'نص الرد')

    def test_all_models_fail_raises(self):
        def boom(m):
            raise RuntimeError('down')
        client = FakeClient([boom] * len(chat_ai.CHAT_MODELS))
        with self.assertRaises(RuntimeError):
            run(client)

    def test_context_note_image_and_history_are_sent(self):
        client = FakeClient([lambda m: iter([text_chunk('ok')])])
        hist = [{'role': 'user', 'text': 'hi'}, {'role': 'assistant', 'text': 'hello'}, {'role': 'user', 'text': '  '}]
        run(client, history=hist, image_jpeg=b'x', image_note='exact match: Milk 1L (id P001), confidence 90%', product_ctx='Milk 1L')
        contents = client.calls[0].contents
        self.assertEqual([c.role for c in contents], ['user', 'model', 'user'])  # blank turn dropped
        last = contents[-1].parts
        self.assertEqual([p.kind for p in last], ['bytes', 'text'])
        self.assertIn('Milk 1L', last[1].text)
        self.assertIn('image match', last[1].text)

    def test_system_prompt_has_catalogue_and_cards_rule(self):
        self.assertIn('P001|Milk 1L|Dairy', chat_ai.SYSTEM)
        self.assertIn('show_products', chat_ai.SYSTEM)


class ChainTests(unittest.TestCase):
    def setUp(self):
        chat_ai._down.clear()

    def test_failed_model_is_skipped_next_time(self):
        calls = []

        def fn(model):
            calls.append(model)
            if model == 'a':
                raise RuntimeError('404 NOT_FOUND')
            return model
        self.assertEqual(chat_ai.run_chain(['a', 'b', 'c'], fn), 'b')
        calls.clear()
        self.assertEqual(chat_ai.run_chain(['a', 'b', 'c'], fn), 'b')
        self.assertEqual(calls, ['b'])  # 'a' is on cooldown, not retried

    def test_all_on_cooldown_still_tries_everything(self):
        def boom(model):
            raise RuntimeError('429 RESOURCE_EXHAUSTED')
        with self.assertRaises(RuntimeError):
            chat_ai.run_chain(['a', 'b'], boom)
        seen = []

        def ok(model):
            seen.append(model)
            return model
        self.assertEqual(chat_ai.run_chain(['a', 'b'], ok), 'a')

    def test_bad_request_does_not_bench_the_model(self):
        def bad(model):
            raise RuntimeError('400 INVALID_ARGUMENT')
        with self.assertRaises(RuntimeError):
            chat_ai.run_chain(['a'], bad)
        self.assertEqual(chat_ai.order(['a', 'b']), ['a', 'b'])


if __name__ == '__main__':
    unittest.main()
