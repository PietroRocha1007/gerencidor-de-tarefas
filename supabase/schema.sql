create table if not exists public.tarefas (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null default auth.uid()
        references auth.users (id) on delete cascade,
    nome text not null,
    status text not null default 'Pendente'
        check (status in ('Pendente', 'Concluída')),
    prazo date,
    legacy_key text,
    created_at timestamptz not null default now(),
    constraint tarefas_user_legacy_key_unique unique (user_id, legacy_key)
);

create index if not exists tarefas_user_created_idx
    on public.tarefas (user_id, created_at, id);

alter table public.tarefas enable row level security;

revoke all on table public.tarefas from anon, authenticated, public;
grant select, insert, update, delete on table public.tarefas to authenticated;

drop policy if exists tarefas_select_own on public.tarefas;
create policy tarefas_select_own
    on public.tarefas
    for select
    to authenticated
    using ((select auth.uid()) = user_id);

drop policy if exists tarefas_insert_own on public.tarefas;
create policy tarefas_insert_own
    on public.tarefas
    for insert
    to authenticated
    with check ((select auth.uid()) = user_id);

drop policy if exists tarefas_update_own on public.tarefas;
create policy tarefas_update_own
    on public.tarefas
    for update
    to authenticated
    using ((select auth.uid()) = user_id)
    with check ((select auth.uid()) = user_id);

drop policy if exists tarefas_delete_own on public.tarefas;
create policy tarefas_delete_own
    on public.tarefas
    for delete
    to authenticated
    using ((select auth.uid()) = user_id);
