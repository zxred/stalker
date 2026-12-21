using System;
using FlaxEngine;

namespace Stalker
{
    // GetKeyDown compares two frame snapshots. A tap can begin and end between them,
    // especially on a streamed keyboard. Retain the press until the next game update.
    internal sealed class PlayerButtons
    {
        [Flags]
        internal enum Press
        {
            None = 0, Lamp = 1, Jump = 2, Back = 4, Confirm = 8, Secondary = 16, Click = 32,
            Up = 64, Down = 128, Left = 256, Right = 512
        }

        private Press _held;
        private Press _pending;

        internal void Listen()
        {
            Input.KeyDown += KeyDown;
            Input.KeyUp += KeyUp;
            Input.MouseDown += MouseDown;
            Input.MouseUp += MouseUp;
            if (Screen.MainWindow) Screen.MainWindow.LostFocus += Reset;
        }

        internal void Stop()
        {
            Input.KeyDown -= KeyDown;
            Input.KeyUp -= KeyUp;
            Input.MouseDown -= MouseDown;
            Input.MouseUp -= MouseUp;
            if (Screen.MainWindow) Screen.MainWindow.LostFocus -= Reset;
            Reset();
        }

        private static Press Key(KeyboardKeys key) => key switch
        {
            KeyboardKeys.F => Press.Lamp,
            KeyboardKeys.Spacebar => Press.Jump,
            KeyboardKeys.Escape => Press.Back,
            KeyboardKeys.Return => Press.Confirm,
            KeyboardKeys.ArrowUp or KeyboardKeys.W => Press.Up,
            KeyboardKeys.ArrowDown or KeyboardKeys.S => Press.Down,
            KeyboardKeys.ArrowLeft or KeyboardKeys.A => Press.Left,
            KeyboardKeys.ArrowRight or KeyboardKeys.D => Press.Right,
            _ => Press.None
        };

        private static Press Button(MouseButton button) => button switch
        {
            MouseButton.Right => Press.Secondary,
            MouseButton.Left => Press.Click,
            _ => Press.None
        };

        private void Down(Press bit)
        {
            _pending |= bit & ~_held;
            _held |= bit;
        }

        internal void KeyDown(KeyboardKeys key) => Down(Key(key));
        internal void KeyUp(KeyboardKeys key) => _held &= ~Key(key);
        internal void MouseDown(Float2 position, MouseButton button) => Down(Button(button));
        internal void MouseUp(Float2 position, MouseButton button) => _held &= ~Button(button);

        internal Press Read()
        {
            var pressed = _pending;
            _pending = Press.None;
            return pressed;
        }

        internal void Reset() => _held = _pending = Press.None;
    }
}
