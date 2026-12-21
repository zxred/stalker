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
        };

        private void CreateMaterials()
        {
            foreach (var name in _assets.Where(p => p.Value is Material).Select(p => p.Key).ToArray())
            {
                switch (name)
                {
                    case "floor": MakeFloor(); continue;
                    case "chip": MakeChip(); continue;
                    case "shaft": MakeShaft(); continue;
                    case "airborne": MakeMotes(); continue;
                    case "blue": case "plaster": case "moss": case "concrete":
                        MakeWall(name);
                        continue;
                }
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
                var info = MaterialInfo.CreateDefault();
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
                    var sky = graph.Code("Output0 = Input0 * 1.68;");
                    Surface.Wire(albedo, 1, sky, 0);
                    graph.Output(sky, 8, 3);
                }
                else
                {
                    var mix = graph.Code("Output0 = float4(Input0.rgb * max(.13, Input1.r) * float3(" + tint + "), 1);");
                    Surface.Wire(albedo, 1, mix, 0);
                    Surface.Wire(graph.Node(1, 12, -420, -65), 0, mix, 1);
                    graph.Output(mix, 8, 1);
                    OpeningLight(graph, mix);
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
            var info = MaterialInfo.CreateDefault();
            info.ShadingModel = MaterialShadingModel.Unlit;
            info.BlendMode = MaterialBlendMode.Transparent;
            info.CullMode = CullMode.TwoSided;
            info.FeaturesFlags |= MaterialFeaturesFlags.DisableDepthWrite | MaterialFeaturesFlags.DisableShadows;
            using var graph = NewMaterial("glass", info);
            var dye = graph.Code(@"
float etched = saturate((Input1.g - .265) * 2.25 + .45);
float3 enamel = Input0.rgb * (.41 + .59 * Input0.rgb);
Output0 = float4(enamel * (.18 + etched * .98), 1);
Output1 = (.986 - .043 * etched).xxxx;");
            Surface.Wire(graph.Node(1, 12, -530, -450), 0, dye, 0);
            Surface.Wire(graph.Texture(_assets["concrete_D"], false, 0), 1, dye, 1);
            graph.Output(dye, 8, 3);
            graph.Output(dye, 9, 9);
            graph.Commit();
        }

        private void MakeLens()
        {
            var info = MaterialInfo.CreateDefault();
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
Output0 = float4(saturate(.5 + .5 * xy * (.986 + .013*r)),0,1);
Output1 = (fade * (1 - .117*r)).xxxx;", -720);
            Surface.Wire(graph.Node(1, 6, -1010, -250), 1, lens, 0);
            var capture = graph.Node(5, 7, -230, -420);
            Surface.Wire(lens, 8, capture, 0);
            // Lens coating separates wavelengths at the two weak rings in the IES profile.
            // Use the lagged light axis in camera space, so the fringe doesn't stick to screen centre.
            var cone = graph.Parameter("Beam", "5aebda48-03b8-4ed8-bd05-df39a17b36f7", new Float4(0,0,0,1.77778f), -459,281);
            var composite = graph.Code(@"
float2 xy = Input2.xy*2-1;
float3 dir = normalize(float3(xy.x*1.19175,-xy.y*1.19175/max(1,Input3.w),1));
float k = dot(dir,Input3.xyz);
float red = 1-smoothstep(.0008,.0043,abs(k-.953));
float blue = 1-smoothstep(.0008,.0043,abs(k-.956));
float outside = 1-smoothstep(.001,.005,abs(k-.927));
float3 separation = float3(red,-.42*(red+blue),blue+outside*.38);
float response = smoothstep(.11,.54,dot(Input0.rgb,float3(.21,.72,.07)));
float3 corrected = Input0.rgb * (1+separation*.009*response);
Output0 = float4(corrected * Input1.x, 1);", -120, -120);
            Surface.Wire(capture, 1, composite, 0);
            Surface.Wire(lens, 9, composite, 1);
            Surface.Wire(lens, 8, composite, 2);
            Surface.Wire(cone, 0, composite, 3);
            graph.Output(composite, 8, 3);
            graph.Commit();
        }
    }
}
#endif
