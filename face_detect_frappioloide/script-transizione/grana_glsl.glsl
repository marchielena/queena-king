// GRANA SULLA FOTO: la foto si riempie di puntini (grana) e righe orizzontali che scivolano (glitch).
// uGrana (0..1) arriva dal pannello (Grana). A 0 la foto e' intatta, a 1 restano solo puntini sparsi.
uniform float uGrana;
uniform float uTempo;
out vec4 fragColor;
float h(vec2 p){ return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
void main(){
	vec2 uv = vUV.st;
	vec2 res = uTDOutputInfo.res.zw;
	// righe glitch: ogni fascia orizzontale puo' scivolare di lato
	float riga = floor(uv.y * 90.0);
	float scatto = step(0.78 - 0.5 * uGrana, h(vec2(riga, floor(uTempo * 12.0))));
	uv.x += (h(vec2(riga, 3.0)) - 0.5) * 0.18 * uGrana * scatto;
	vec4 c = texture(sTD2DInputs[0], uv);
	float lum = dot(c.rgb, vec3(0.299, 0.587, 0.114));
	// grana: puntini di 3 pixel; piu' Grana c'e', meno puntini restano (restano di piu' i chiari)
	vec2 cella = floor(gl_FragCoord.xy / 3.0);
	float r = h(cella + floor(uTempo * 15.0));
	float tieni = step(r, (1.0 - 0.93 * uGrana) * (0.55 + 0.9 * lum));
	float mix_ = smoothstep(0.0, 0.08, uGrana);
	vec3 col = mix(c.rgb, c.rgb * tieni * 1.25, mix_);
	fragColor = TDOutputSwizzle(vec4(col, c.a));
}
