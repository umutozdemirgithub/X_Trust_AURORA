import unittest
from concurrent.futures import ThreadPoolExecutor
from xtrust.application.events import EventBus

class EventBusTests(unittest.TestCase):
    def test_order(self):
        bus = EventBus()
        first = bus.publish("module", "Overview")
        second = bus.publish("mode", "Expert")
        self.assertEqual(bus.since(), (first, second))
        self.assertEqual(bus.since(first.sequence), (second,))

    def test_concurrent_publish(self):
        bus = EventBus(100)
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(lambda i: bus.publish("job", str(i)), range(100)))
        self.assertEqual([e.sequence for e in bus.since()], list(range(1, 101)))

    def test_overflow(self):
        bus = EventBus(1)
        bus.publish("a", "1")
        bus.publish("a", "2")
        with self.assertRaises(OverflowError):
            bus.since()
        self.assertEqual(bus.since(1)[0].value, "2")

    def test_invalid(self):
        bus = EventBus()
        with self.assertRaises(ValueError):
            bus.publish("", "x")
        with self.assertRaises(ValueError):
            bus.since(1)
        with self.assertRaises(ValueError):
            EventBus(0)
