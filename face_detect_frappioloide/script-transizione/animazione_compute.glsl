// =====================================================================
// ANIMAZIONE DEI PIXEL: persona -> si allontana -> torna a formare il fiore
// ---------------------------------------------------------------------
// Ogni pixel (punto) viene calcolato qui, uno alla volta, dalla scheda video.
// Ingressi:  0 = i pixel della persona (posizione P e colore Color)
//            1 = i pixel del fiore    (stessa griglia: il pixel n corrisponde al pixel n)
// Uscita:    posizione P e colore Color del pixel in questo istante.
// I numeri arrivano dal pannello del contenitore volto_fiore:
//   uAnim  = (Pdiss, Pric, Raggio, Disordine)   avanzamenti 0..1 e forza del movimento
//   uAnim2 = (Ritardo, Curva, Tempo, Livelli)   sfasamento, curvatura del ritorno, secondi, livelli colore
//   uAnim3 = (Luminosita, CentroX, CentroY, 0)   centro da cui i pixel si allontanano (il volto)
// COSA CAMBIARE: quasi tutto si regola dal pannello. Dentro il codice puoi cambiare
//   0.25 + r3        -> quanto sono diverse le distanze percorse dai pixel
//   0.04             -> ampiezza del tremolio mentre i pixel volano
//   sin(3.14159*q)   -> la forma dell'arco del ritorno
// =====================================================================
float hash(uint n) {
	return fract(sin(float(n) * 12.9898) * 43758.5453);
}

void main() {
	const uint id = TDIndex();
	if (id >= TDNumElements())
		return;

	vec3 a = TDIn_P(0, id);          // pixel della persona
	vec4 ca = TDIn_Color(0, id);
	vec3 b = TDIn_P(1, id);          // pixel corrispondente del fiore
	vec4 cb = TDIn_Color(1, id);

	float pd = uAnim.x;              // avanzamento dissoluzione 0..1
	float pr = uAnim.y;              // avanzamento ricomposizione 0..1
	float raggio = uAnim.z;
	float disordine = uAnim.w;
	float ritardo = uAnim2.x;
	float curva = uAnim2.y;
	float tempo = uAnim2.z;
	float livelli = uAnim2.w;

	// tre numeri casuali fissi per questo pixel
	float r1 = hash(id);
	float r2 = hash(id + 7919u);
	float r3 = hash(id + 104729u);

	// ogni pixel parte e arriva in un momento un po' diverso (sfasamento)
	float d = smoothstep(0.0, 1.0, clamp((pd - ritardo * r1) / (1.0 - ritardo + 1e-4), 0.0, 1.0));
	float q = smoothstep(0.0, 1.0, clamp((pr - ritardo * r2) / (1.0 - ritardo + 1e-4), 0.0, 1.0));

	// direzione verso l'ESTERNO della figura (dal centro dello schermo verso il pixel) + un po' di caso
	vec2 dir = a.xy - uAnim3.yz;     // direzione a partire dal centro (il volto), verso l'esterno
	float lun = length(dir);
	dir = lun > 1e-4 ? dir / lun : vec2(r1 - 0.5, r2 - 0.5);
	float ang = (r2 - 0.5) * 6.28318;
	vec2 caso = vec2(cos(ang), sin(ang));
	// sparpagliamento CASUALE: ogni pixel va in una direzione sua (poco 'verso l'esterno', molto a caso)
	vec2 spinta = normalize(dir * 0.3 + caso * disordine) * raggio * (0.25 + r3 * 1.4);

	// tremolio lento mentre il pixel vola
	vec2 onda = vec2(sin(tempo * 2.1 + r1 * 6.28), cos(tempo * 1.7 + r2 * 6.28)) * 0.05 * disordine;
	vec3 fuori = a + vec3((spinta + onda) * d, (r3 - 0.5) * 0.5 * d * disordine);

	// ritorno verso il fiore, con un arco (curva) invece di una linea retta
	vec3 arco = vec3(-dir.y, dir.x, 0.0) * sin(3.14159 * q) * curva * (r1 - 0.5);
	vec3 pos = mix(fuori, b, q) + arco;

	// colore: quello della persona (a pochi livelli, come il fiore) che diventa quello del fiore
	vec4 cp = vec4(floor(ca.rgb * uAnim3.x * livelli + 0.5) / livelli, ca.a);
	vec4 col = mix(cp, cb, q);

	P[id] = pos;
	Color[id] = col;
}
