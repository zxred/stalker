#if FLAX_EDITOR
using System.Collections.Generic;
using System.Linq;
using FlaxEngine;

namespace Stalker
{
    public sealed partial class PrometheusImporter
    {
        // Pigments and finishes share the scanned relief and packed occlusion / roughness / metal maps.
        private static readonly Dictionary<string, (string Source, string Tint)> Finishes = new()
        {
            ["dark"] = ("steel", ".17, .18, .19"),
            ["machine"] = ("steel", ".24, .33, .29"),
            ["clay"] = ("brick", "1.03, .86, .73"),
            ["aluminium"] = ("steel", "1.36, 1.64, 1.71"),
            ["porcelain"] = ("concrete", "1.25, 1.19, 1.06"),
            ["brass"] = ("steel", "1.37, .98, .36"),
            ["cloth"] = ("plaster", ".052, .042, .055"),
            ["screen"] = ("plaster", "1.35, 1.29, 1.13"),
            ["splinter"] = ("wood", "1.67, 1.49, 1.24"),
        };

        private void CreateMaterials()
        {
            foreach (var name in _assets.Where(p => p.Value is Material).Select(p => p.Key).ToArray())
            {
                if (name == "lens")
                {
                    MakeLens();
                    continue;
                }
                if (name == "glass")
                {
                    MakeGlass();
                    continue;
                }
                var info = MaterialInfo.Default;
                if (name == "birch")
                {
                    info.ShadingModel = MaterialShadingModel.Unlit;
                    info.FeaturesFlags |= MaterialFeaturesFlags.DisableShadows;
                }
                if (name is "cloth" or "screen" or "notice" or "birch")
                    info.CullMode = CullMode.TwoSided;
                using var graph = NewMaterial(name, info);
                var (source, tint) = Finishes.TryGetValue(name, out var finish) ? finish : (name, "1, 1, 1");
                var albedo = graph.Texture(_assets[source + "_D"], false, 0);
                if (name == "birch")
                {
                    var sky = graph.Code("Output0 = Input0 * 3.8;");
                    Surface.Wire(albedo, 1, sky, 0);
                    graph.Output(sky, 8, 3);
                }
                else
                {
                    var mix = graph.Code("Output0 = float4(Input0.rgb * Input1.rrr * float3(" + tint + "), 1);");
                    Surface.Wire(albedo, 1, mix, 0);
                    Surface.Wire(graph.Node(1, 12, -420, -65), 0, mix, 1);
                    graph.Output(mix, 8, 1);
                    if (_assets.TryGetValue(source + "_N", out var n))
                        graph.Output(graph.Texture(n, true, 1), 1, 8);
                    if (_assets.TryGetValue(source + "_ARM", out var packed))
                    {
                        var arm = graph.Texture(packed, false, 2);
                        graph.Output(arm, 2, 7);
                        graph.Output(arm, 3, 6);
                        graph.Output(arm, 4, 4);
                    }
                }
                graph.Commit();
            }
        }

        private void MakeGlass()
        {
            var info = MaterialInfo.Default;
            info.ShadingModel = MaterialShadingModel.Unlit;
            info.BlendMode = MaterialBlendMode.Transparent;
            info.CullMode = CullMode.TwoSided;
            info.FeaturesFlags |= MaterialFeaturesFlags.DisableDepthWrite | MaterialFeaturesFlags.DisableShadows;
            using var graph = NewMaterial("glass", info);
            var dye = graph.Code(@"
float etched = saturate(Input1.g * .86 + .38);
Output0 = float4(Input0.rgb * (1.3 + etched * 1.8), 1);
Output1 = (.89 - .19 * etched).xxxx;");
            Surface.Wire(graph.Node(1, 12, -530, -450), 0, dye, 0);
            Surface.Wire(graph.Texture(_assets["concrete_D"], false, 0), 1, dye, 1);
            graph.Output(dye, 8, 3);
            graph.Output(dye, 9, 9);
            graph.Commit();
        }

        private void MakeLens()
        {
            var info = MaterialInfo.Default;
            info.Domain = MaterialDomain.PostProcess;
            info.PostFxLocation = MaterialPostFxLocation.AfterAntiAliasingPass;
            info.ShadingModel = MaterialShadingModel.Unlit;
            using var graph = NewMaterial("lens", info);
            var lens = graph.Code(@"
float2 xy = Input0.xy * 2 - 1;
float r = dot(xy,xy);
float2 q = abs(xy) - float2(.804, .713);
q.x *= 1.55;
float frame = length(max(q,0)) + min(max(q.x,q.y),0);
float fade = 1 - smoothstep(.267, .291, frame);
Output0 = float4(saturate(.5 + .5 * xy * (.928 + .069*r)),0,1);
Output1 = (fade * (1 - .16*r)).xxxx;", -720);
            Surface.Wire(graph.Node(1, 6, -1010, -250), 1, lens, 0);
            var capture = graph.Node(5, 7, -230, -420);
            Surface.Wire(lens, 8, capture, 0);
            var composite = graph.Code("Output0 = float4(Input0.rgb * Input1.x, 1);", -120, -120);
            Surface.Wire(capture, 1, composite, 0);
            Surface.Wire(lens, 9, composite, 1);
            graph.Output(composite, 8, 3);
            graph.Commit();
        }
    }
}
#endif
