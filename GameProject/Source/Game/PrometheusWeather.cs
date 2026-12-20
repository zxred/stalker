#if FLAX_EDITOR
using FlaxEngine;
using FlaxEditor.Surface;

namespace Stalker
{
    public sealed partial class PrometheusImporter
    {
        private SurfaceNode Map(Surface graph, string name, float x, float y, SurfaceNode uv = null, int port = 8)
        {
            var node = graph.Node(5, (ushort)(name.EndsWith("_N") ? 4 : 1), x, y, _assets[name].ID);
            if (uv != null)
                Surface.Wire(uv, port, node, 0);
            return node;
        }

        private void MakeFloor()
        {
            using var graph = NewMaterial("floor", MaterialInfo.Default);
            var position = graph.Node(1, 2, -1740, -485);
            // Back-project the exact geometry of the south window along the directional light.
            var project = graph.Code(@"
float3 p = Input0.xyz * .01;
float travel = p.z + 8;
float2 opening = float2((p.x-.34*travel)/22 + .5, (6.27 - (p.y+.37*travel))/5.65);
Output0 = float4(saturate(opening),0,1);
Output1 = float4(saturate((p.xz+float2(16,8))/float2(32,52)),0,1);
Output2 = float4(opening, travel, p.y);", -1410,-440);
            Surface.Wire(position, 0, project, 0);
            var detailUv = graph.Code(@"
float2 uv = Input0.xz * .01;
Output0 = float4(float2(uv.x*2.9-uv.y*.88,uv.y*2.9+uv.x*.88),0,1);", -1410,60);
            Surface.Wire(position, 0, detailUv, 0);
            var wet = Map(graph, "Patina", -859,-430, project,9);
            var sun = Map(graph, "Transmission", -859,-660, project);
            var normal = Map(graph, "floor_N", -859, 268);
            var concrete = Map(graph, "floor_D", -859, 510);
            var relief = Map(graph, "Pores_N", -859, 16, detailUv);
            var arm = Map(graph, "floor_ARM", -859, 765);
            var finish = graph.Code(@"
float4 pos = Input5;
float w = saturate(Input0.r) * (1 - smoothstep(.48,1.9,pos.w));
float damp = saturate(Input0.g);
float3 base = Input1.rgb * (1.03 - damp*.28) * lerp(1, .41, w);
float2 detail = Input2.xy + Input3.xy * .44;
float2 film = lerp(detail, Input3.xy*.027, w);
float2 edge = min(pos.xy,1-pos.xy);
float aperture = saturate(70*min(edge.x,edge.y)) * saturate(pos.z*3) * (1-smoothstep(13.45,14.18,pos.z));
float3 glass = Input4.rgb;
float3 sun = lerp(float3(1,.92,.78), glass, aperture*.83);
float3 baseWithShadow = base * sun;
Output0 = float4(baseWithShadow,1);
Output1 = lerp(.88,.04,w).xxxx;
Output2 = float4(normalize(float3(film,max(.38,1-dot(film,film)*.5))),1);
Output3 = float4(base*(glass*aperture*2.85+.023),1);", -295,-264);
            Surface.Wire(wet, 1, finish, 0);
            Surface.Wire(concrete, 1, finish, 1);
            Surface.Wire(normal, 1, finish, 2);
            Surface.Wire(relief, 1, finish, 3);
            Surface.Wire(sun, 1, finish, 4);
            Surface.Wire(project, 10, finish, 5);
            graph.Output(finish, 8, 1);
            graph.Output(finish, 9, 6);
            graph.Output(finish, 10, 8);
            graph.Output(finish, 11, 3);
            graph.Output(arm, 2, 7);
            graph.Commit();
        }

        private void MakeWall(string key)
        {
            using var graph = NewMaterial(key, MaterialInfo.Default);
            var coords = graph.Code(@"
float2 uv = Input0.xy;
Output0 = float4(uv*float2(7.87,8.35)+float2(.35,.07),0,1);
Output1 = float4(uv*1.173 + float2(.18,.73),0,1);
Output2 = float4(uv*.657 + float2(.61,.21),0,1);", -1500,-120);
            Surface.Wire(graph.Node(5, 2, -1750, -245), 0, coords, 0);
            var baseColor = Map(graph, key+"_D", -890, -700);
            var concrete = Map(graph, "concrete_D", -890, -465, coords, 9);
            var clay = Map(graph, "brick_D", -890, -225, coords, 9);
            var moss = Map(graph, "moss_D", -890, 15, coords, 10);
            var packed = Map(graph, key+"_ARM", -890, 255);
            var normal = Map(graph, key+"_N", -890, 496);
            var pores = Map(graph, "Pores_N", -890, 733, coords);
            var finish = graph.Code(@"
float3 mask = Input0.rgb;
// Plain objects use a grey vertex tint. The shell's green and blue channels are independent.
float painted = step(.025,abs(mask.r-mask.g)+abs(mask.g-mask.b));
float humidity = smoothstep(.035,.94,mask.b+Input4.g*.49) * painted;
float erosion = smoothstep(.082,.91,mask.g+(Input2.r-.3)*.65) * painted;
float3 wall = lerp(Input1.rgb,Input2.rgb,saturate(erosion*1.71));
wall = lerp(wall,Input3.rgb,smoothstep(.64,.99,erosion));
wall = lerp(wall,Input4.rgb*.78,humidity*.79);
wall *= (.72+.43*Input2.g)*max(.18,mask.r)*(1-.28*humidity);
float2 micro = Input6.xy + Input7.xy * (.245+.33*erosion);
Output0 = float4(wall,1);
Output1 = lerp(clamp(Input5.g,.56,.95),.19,humidity).xxxx;
Output2 = float4(normalize(float3(micro,max(.37,Input6.z))),1);
Output3 = float4(wall*.013,1);", -235,-151);
            Surface.Wire(graph.Node(1,12,-531,-430), 0, finish, 0);
            Surface.Wire(baseColor,1,finish,1);
            Surface.Wire(concrete,1,finish,2);
            Surface.Wire(clay,1,finish,3);
            Surface.Wire(moss,1,finish,4);
            Surface.Wire(packed,1,finish,5);
            Surface.Wire(normal,1,finish,6);
            Surface.Wire(pores,1,finish,7);
            graph.Output(finish,8,1);
            graph.Output(finish,9,6);
            graph.Output(finish,10,8);
            graph.Output(finish,11,3);
            graph.Output(packed,2,7);
            graph.Commit();
        }

        private void MakeChip()
        {
            using var graph = NewMaterial("chip", MaterialInfo.Default);
            var backing = graph.Code(@"
Output0 = float4(Input0.rgb*.37,1);
Output1 = float4(.063,.063,.063,.063);
Output2 = float4(.65,.65,.65,.65);");
            Surface.Wire(graph.Node(1,12,-480,-100),0,backing,0);
            graph.Output(backing,8,1);
            graph.Output(backing,9,6);
            graph.Output(backing,10,5);
            graph.Commit();
        }

        private static MaterialInfo Air()
        {
            var info = MaterialInfo.Default;
            info.BlendMode = MaterialBlendMode.Additive;
            info.CullMode = CullMode.TwoSided;
            info.ShadingModel = MaterialShadingModel.Unlit;
            info.OpacityThreshold = .00001f;
            info.FeaturesFlags |= MaterialFeaturesFlags.DisableDepthWrite | MaterialFeaturesFlags.DisableShadows |
                                  MaterialFeaturesFlags.DisableFog | MaterialFeaturesFlags.DisableDistortion;
            return info;
        }

        private void MakeShaft()
        {
            using var graph = NewMaterial("shaft", Air());
            var soft = graph.Code(@"
float2 uv = Input0.xy;
float falloff = saturate(1-abs(uv.x*2-1));
float axial = smoothstep(0,.09,uv.y)*(1-smoothstep(.61,1,uv.y));
float fresnel = pow(1-saturate(abs(dot(Input1.xyz,Input2.xyz))),3);
float angular = (1-fresnel) * (.44 + .56*pow(saturate(abs(dot(normalize(float3(.34,-.37,1)),Input2.xyz))),4));
float shimmer = .912 + .088*sin(Input4.x*.39+Input3.g*3.4+uv.y*6);
float density = falloff*falloff*axial*angular*shimmer;
Output0 = float4(Input3.rgb*.38,1);
Output1 = (density*.42).xxxx;");
            Surface.Wire(graph.Node(5,2,-505,-482),0,soft,0);
            Surface.Wire(graph.Node(1,4,-505,-272),0,soft,1);
            Surface.Wire(graph.Node(1,5,-505,-95),0,soft,2);
            Surface.Wire(graph.Node(1,12,-505,98),0,soft,3);
            Surface.Wire(graph.Node(7,3,-505,261),0,soft,4);
            graph.Output(soft,8,3);
            graph.Output(soft,9,9);
            graph.Commit();
        }

        private void MakeMotes()
        {
            using var graph = NewMaterial("airborne", Air());
            var uv = graph.Node(5,2,-1000,-220);
            var pigment = graph.Node(1,12,-1000,-44);
            var time = graph.Node(7,3,-1000,116);
            var eye = graph.Node(1,3,-1000,274);
            var world = graph.Node(1,2,-1000,469);
            var lamp = graph.Parameter("Emitter", "e2600e74-49e1-4f4c-bdb4-c112dfc8667c", Float4.Zero, -959,666);
            var axis = graph.Parameter("Axis", "56fd5822-33ac-4180-bc9f-b9b31019f05f", new Float4(0,0,1,0), -959,811);
            var floatAround = graph.Code(@"
float2 corner = Input0.xy * 2 - 1;
float seed = Input1.r * 6.283185;
float t = Input2.x*(.36+Input1.b*.42)+seed;
float3 drift = float3(7*sin(t*.71+seed),14*cos(t*.81)+6*sin(t*.37+seed),9*sin(t*.62));
float3 look = normalize(Input3.xyz);
float3 side = normalize(cross(float3(0,1,0),look) + float3(.00001,0,0));
float3 up = cross(look,side);
float size = .19 + .56*Input1.b;
float3 billboard = size*(corner.x*side-corner.y*up);
Output0 = float4(drift+billboard-float3(corner.x*.6,-corner.y*.6,0),0);", -355,425);
            Surface.Wire(uv,0,floatAround,0);
            Surface.Wire(pigment,0,floatAround,1);
            Surface.Wire(time,0,floatAround,2);
            Surface.Wire(eye,1,floatAround,3);
            graph.Output(floatAround,8,11);
            var light = graph.Code(@"
float2 disc = Input0.xy*2-1;
float pointMask = pow(saturate(1-dot(disc,disc)),2);
float3 relative = Input2.xyz-Input3.xyz;
float range = length(relative);
float alignment = dot(relative/max(.01,range),Input4.xyz);
float beam = smoothstep(.906,.983,alignment)*Input3.w*(1-smoothstep(218,1590,range));
float flick = sin(Input5.x*.96+Input1.r*25);
float flicker = .57+.43*flick*flick;
float sun = Input1.g*Input1.g;
float fade = smoothstep(18,79,range)*(1-smoothstep(1190,2400,range));
Output0 = float4(float3(1,.83,.57)*sun*2.4+float3(.75,.92,1)*beam*3.65,1);
Output1 = (pointMask * fade * flicker * .72).xxxx;", -341,-242);
            Surface.Wire(uv,0,light,0);
            Surface.Wire(pigment,0,light,1);
            Surface.Wire(world,0,light,2);
            Surface.Wire(lamp,0,light,3);
            Surface.Wire(axis,0,light,4);
            Surface.Wire(time,0,light,5);
            graph.Output(light,8,3);
            graph.Output(light,9,9);
            graph.Commit();
        }
    }
}
#endif
