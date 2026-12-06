import { defineParams } from '@sveltejs/kit/params';

// Rotas como /leilao/[leilao=id] só casam com número e já entregam o número (não texto).
// /leilao/abc vira 404 sem nem chamar a API.
export const params = defineParams({
	id: (valor) => (/^[1-9]\d{0,9}$/.test(valor) ? Number(valor) : undefined)
});
