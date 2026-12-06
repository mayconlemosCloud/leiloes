// Datas sempre no horário de Brasília, que é o dos leilões (mesmo com o celular em outro fuso).
const formato = new Intl.DateTimeFormat('pt-BR', {
	weekday: 'short',
	day: '2-digit',
	month: '2-digit',
	hour: '2-digit',
	minute: '2-digit',
	timeZone: 'America/Sao_Paulo'
});

/** "seg., 07/12, 10:00". Sem data vira "Data a confirmar". */
export function quando(iso: string | null | undefined): string {
	return iso ? formato.format(new Date(iso)) : 'Data a confirmar';
}
