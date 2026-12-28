-- Apply before setting NN_TIP_PHOTOS=1. Existing service-role-only table.
alter table public.nn_community_tips add column if not exists photo_rgb text
 check (photo_rgb is null or (length(photo_rgb)=76800 and photo_rgb ~ '^[A-Za-z0-9+/]+$'));
