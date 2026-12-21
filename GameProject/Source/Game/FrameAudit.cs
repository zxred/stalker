using System;
using System.Collections.Generic;
using System.IO;
using FlaxEngine;
using Stopwatch = System.Diagnostics.Stopwatch;

namespace Stalker
{
    // Count completed render frames using wall time. Simulation deltas are clamped by the player.
    internal sealed class FrameAudit
    {
        private readonly string _report;
        private readonly int _profile;
        private readonly Stopwatch _clock = new();
        private readonly List<double> _times = new(2048);
        private int _lastFrame;
        private double _lastTick, _lastMemory;
        private ulong _peak;
        private string _area;

        internal FrameAudit(string folder, int profile)
        {
            _profile = profile;
            _report = Path.Combine(folder, "frames.csv");
            var gpu = GPUDevice.Instance;
            string source = gpu.RendererType == RendererType.DirectX12 ? "DXGI budget" : "Flax resource estimate";
            File.WriteAllText(Path.Combine(folder, "device.txt"),
                $"{gpu.Adapter.Description}\n{gpu.RendererType}\n{source}\n{RecorderSettings.Names[profile]}\n");
            File.WriteAllText(_report, "view,profile,width,height,frames,seconds,avg_fps,p95_ms,p99_ms,peak_local_bytes,avg_60fps,within_3200MB\n");
            Debug.Log("Prometheus: benchmark report " + _report);
        }

        internal void Begin(string area)
        {
            _area = area;
            _lastFrame = MainRenderTask.Instance.FrameCount;
            _peak = 0;
            _lastTick = _lastMemory = 0;
            _times.Clear();
            _clock.Restart();
        }

        internal bool Sample()
        {
            var frame = MainRenderTask.Instance.FrameCount;
            if (frame == _lastFrame)
                return false;
            double now = _clock.Elapsed.TotalSeconds;
            if (now < 2 || _lastTick < 2)
            {
                _lastFrame = frame;
                _lastTick = now;
                return false;
            }
            int count = frame - _lastFrame;
            double ms = 1000 * (now - _lastTick) / count;
            for (int i = 0; i < count; i++) _times.Add(ms);
            _lastFrame = frame;
            _lastTick = now;
            if (now - _lastMemory >= .25)
            {
                _peak = Math.Max(_peak, GPUDevice.Instance.MemoryStats.UsedDedicatedMemory);
                _lastMemory = now;
            }
            if (now < 8 || _times.Count < 2)
                return false;
            var size = Screen.Size;
            var result = Summarize(_times);
            var row = FormattableString.Invariant(
                $"{_area},{_profile},{size.X},{size.Y},{_times.Count},{result.Seconds:F4},{result.Fps:F2},{result.P95:F3},{result.P99:F3},{_peak},{result.Fps >= 60},{_peak > 0 && _peak <= 3200000000}");
            File.AppendAllText(_report, row + "\n");
            Debug.Log("Prometheus: " + row);
            return true;
        }

        internal static (double Seconds, double Fps, double P95, double P99) Summarize(List<double> times)
        {
            times.Sort();
            double elapsed = 0;
            foreach (var value in times) elapsed += value;
            double Percentile(double p) => times[(int)Math.Ceiling(p * times.Count) - 1];
            return (elapsed / 1000, 1000 * times.Count / elapsed, Percentile(.95), Percentile(.99));
        }
    }
}
