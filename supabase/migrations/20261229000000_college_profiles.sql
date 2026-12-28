-- College-managed profile fields and public institution logo storage.
alter table public.colleges
    add column if not exists profile_website text,
    add column if not exists profile_email text,
    add column if not exists profile_phone text,
    add column if not exists profile_description text,
    add column if not exists profile_photo_url text;

insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('college-profiles', 'college-profiles', true, 5242880, array['image/png','image/jpeg','image/webp'])
on conflict (id) do update set
    public = excluded.public,
    file_size_limit = excluded.file_size_limit,
    allowed_mime_types = excluded.allowed_mime_types;
