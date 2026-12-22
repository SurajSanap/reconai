CREATE TABLE public.events(event_id text,occurred_at text,category text,amount text);
INSERT INTO public.events VALUES ('001','2026-03-01T00:00:00Z','SMS','2.00');
CREATE TABLE public.writable AS TABLE public.events;
CREATE ROLE recon_reader LOGIN;
GRANT SELECT ON public.events,public.writable TO recon_reader;
GRANT INSERT ON public.writable TO recon_reader;
