-- Covara Risk Studio – Datenbank für Konten (Supabase)
-- Einmal im Supabase-Dashboard ausführen: SQL Editor → New query → alles einfügen → Run.
-- Darf mehrfach ausgeführt werden.

-- Ein Depot plus Einstellungen je Nutzer
create table if not exists public.depots (
  user_id    uuid primary key default auth.uid() references auth.users (id) on delete cascade,
  depot      jsonb,                              -- Positionen: [{tk, sh, ...}] und Quelle
  settings   jsonb not null default '{}'::jsonb, -- Sicherheit, Zeitraum, Stresstest-Regler …
  updated_at timestamptz not null default now()
);

-- Row Level Security: jeder sieht und ändert nur seine eigene Zeile
alter table public.depots enable row level security;

drop policy if exists "eigenes Depot lesen" on public.depots;
drop policy if exists "eigenes Depot anlegen" on public.depots;
drop policy if exists "eigenes Depot ändern" on public.depots;
drop policy if exists "eigenes Depot löschen" on public.depots;

create policy "eigenes Depot lesen" on public.depots
  for select to authenticated using ((select auth.uid()) = user_id);
create policy "eigenes Depot anlegen" on public.depots
  for insert to authenticated with check ((select auth.uid()) = user_id);
create policy "eigenes Depot ändern" on public.depots
  for update to authenticated using ((select auth.uid()) = user_id) with check ((select auth.uid()) = user_id);
create policy "eigenes Depot löschen" on public.depots
  for delete to authenticated using ((select auth.uid()) = user_id);

revoke all on public.depots from anon;
grant select, insert, update, delete on public.depots to authenticated;

-- „Konto löschen“: löscht nur das eigene Konto (das Depot fällt per on delete cascade mit weg).
-- security definer, damit kein geheimer Schlüssel nötig ist; auth.uid() kommt aus dem Anmelde-Token.
create or replace function public.delete_my_account()
returns void
language plpgsql
security definer
set search_path = ''
as $$
begin
  if auth.uid() is null then
    raise exception 'nicht angemeldet';
  end if;
  delete from auth.users where id = auth.uid();
end;
$$;

revoke execute on function public.delete_my_account() from public, anon;
grant execute on function public.delete_my_account() to authenticated;
