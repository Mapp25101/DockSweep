#!/usr/bin/env python3
"""
Docker Cleaner - CLI nástroj pro vyčištění lokálního Docker prostředí
"""

import sys
from typing import Tuple

try:
    import docker
    from docker.errors import APIError, DockerException
except ImportError:
    print("Chyba: Knihovna 'docker' není nainstalována. Spusťte: pip install docker")
    sys.exit(1)

try:
    from rich.console import Console
    from rich.table import Table
    from rich.panel import Panel
    from rich.prompt import Confirm
    from rich import box
except ImportError:
    print("Chyba: Knihovna 'rich' není nainstalována. Spusťte: pip install rich")
    sys.exit(1)


console = Console()


def format_size(size_bytes: int) -> str:
    """Převede velikost v bajtech na čitelný formát."""
    if size_bytes == 0:
        return "0 B"
    
    units = ['B', 'KB', 'MB', 'GB', 'TB']
    unit_index = 0
    size = float(size_bytes)
    
    while size >= 1024 and unit_index < len(units) - 1:
        size /= 1024
        unit_index += 1
    
    return f"{size:.2f} {units[unit_index]}"


def get_docker_client() -> docker.DockerClient:
    """Vytvoří a vrátí Docker klienta."""
    try:
        client = docker.from_env()
        client.ping()
        return client
    except DockerException as e:
        console.print(f"[red bold]Chyba:[/] Nelze se připojit k Docker démonu.", style="red")
        console.print(f"[dim]Detail: {e}[/]")
        console.print("\n[yellow]Ujistěte se, že Docker běží a máte k němu přístup.[/]")
        sys.exit(1)


def get_dangling_images(client: docker.DockerClient) -> Tuple[list, int]:
    """Získá dangling images a jejich celkovou velikost."""
    images = client.images.list(filters={"dangling": True})
    total_size = sum(img.attrs.get('Size', 0) for img in images)
    return images, total_size


def get_stopped_containers(client: docker.DockerClient) -> Tuple[list, int]:
    """Získá zastavené kontejnery a jejich celkovou velikost."""
    containers = client.containers.list(all=True, filters={"status": "exited"})
    total_size = 0
    for container in containers:
        try:
            container_info = client.api.inspect_container(container.id)
            total_size += container_info.get('SizeRw', 0) or 0
        except APIError:
            pass
    return containers, total_size


def get_unused_volumes(client: docker.DockerClient) -> Tuple[list, int]:
    """Získá nepoužívané volumes a jejich celkovou velikost."""
    volumes = client.volumes.list(filters={"dangling": True})
    total_size = 0
    for volume in volumes:
        try:
            volume_info = client.api.inspect_volume(volume.name)
            usage = volume_info.get('UsageData', {})
            if usage:
                total_size += usage.get('Size', 0) or 0
        except APIError:
            pass
    return volumes, total_size


def get_build_cache(client: docker.DockerClient) -> int:
    """Získá velikost build cache."""
    try:
        df = client.df()
        build_cache = df.get('BuildCache', [])
        return sum(item.get('Size', 0) or 0 for item in build_cache)
    except APIError:
        return 0


def display_summary(client: docker.DockerClient) -> dict:
    """Zobrazí přehled Docker prostředí."""
    console.print(Panel.fit(
        "[bold blue]🐳 Docker Cleaner[/bold blue]\n[dim]Nástroj pro vyčištění Docker prostředí[/dim]",
        border_style="blue"
    ))
    
    with console.status("[bold green]Analyzuji Docker prostředí...[/]"):
        dangling_images, images_size = get_dangling_images(client)
        stopped_containers, containers_size = get_stopped_containers(client)
        unused_volumes, volumes_size = get_unused_volumes(client)
        build_cache_size = get_build_cache(client)
    
    # Vytvoření tabulky
    table = Table(
        title="📊 Přehled Docker prostředí",
        box=box.ROUNDED,
        show_header=True,
        header_style="bold cyan"
    )
    
    table.add_column("Kategorie", style="bold")
    table.add_column("Počet", justify="center")
    table.add_column("Velikost", justify="right", style="yellow")
    table.add_column("Stav", justify="center")
    
    # Dangling images
    images_status = "[green]✓ Čisto[/]" if len(dangling_images) == 0 else "[red]⚠ K vyčištění[/]"
    table.add_row(
        "🖼️  Dangling Images",
        str(len(dangling_images)),
        format_size(images_size),
        images_status
    )
    
    # Zastavené kontejnery
    containers_status = "[green]✓ Čisto[/]" if len(stopped_containers) == 0 else "[red]⚠ K vyčištění[/]"
    table.add_row(
        "📦 Zastavené kontejnery",
        str(len(stopped_containers)),
        format_size(containers_size),
        containers_status
    )
    
    # Nepoužívané volumes
    volumes_status = "[green]✓ Čisto[/]" if len(unused_volumes) == 0 else "[red]⚠ K vyčištění[/]"
    table.add_row(
        "💾 Nepoužívané volumes",
        str(len(unused_volumes)),
        format_size(volumes_size),
        volumes_status
    )
    
    # Build cache
    cache_status = "[green]✓ Čisto[/]" if build_cache_size == 0 else "[yellow]📁 Cache[/]"
    table.add_row(
        "🔧 Build cache",
        "-",
        format_size(build_cache_size),
        cache_status
    )
    
    # Celkem
    total_size = images_size + containers_size + volumes_size + build_cache_size
    table.add_section()
    table.add_row(
        "[bold]📈 CELKEM[/bold]",
        "",
        f"[bold red]{format_size(total_size)}[/bold red]",
        ""
    )
    
    console.print()
    console.print(table)
    console.print()
    
    return {
        'dangling_images': dangling_images,
        'images_size': images_size,
        'stopped_containers': stopped_containers,
        'containers_size': containers_size,
        'unused_volumes': unused_volumes,
        'volumes_size': volumes_size,
        'build_cache_size': build_cache_size
    }


def clean_dangling_images(client: docker.DockerClient, images: list) -> int:
    """Smaže dangling images."""
    deleted = 0
    for image in images:
        try:
            client.images.remove(image.id, force=True)
            deleted += 1
        except APIError as e:
            console.print(f"[yellow]Varování:[/] Nelze smazat image {image.short_id}: {e}")
    return deleted


def clean_stopped_containers(client: docker.DockerClient, containers: list) -> int:
    """Smaže zastavené kontejnery."""
    deleted = 0
    for container in containers:
        try:
            container.remove(force=True)
            deleted += 1
        except APIError as e:
            console.print(f"[yellow]Varování:[/] Nelze smazat kontejner {container.short_id}: {e}")
    return deleted


def clean_unused_volumes(client: docker.DockerClient, volumes: list) -> int:
    """Smaže nepoužívané volumes."""
    deleted = 0
    for volume in volumes:
        try:
            volume.remove(force=True)
            deleted += 1
        except APIError as e:
            console.print(f"[yellow]Varování:[/] Nelze smazat volume {volume.name}: {e}")
    return deleted


def clean_build_cache(client: docker.DockerClient) -> int:
    """Vyčistí build cache."""
    try:
        result = client.api.prune_builds()
        return result.get('SpaceReclaimed', 0)
    except APIError:
        return 0


def interactive_menu(client: docker.DockerClient, summary: dict):
    """Interaktivní menu pro výběr, co smazat."""
    console.print(Panel(
        "[bold]🧹 Interaktivní čištění[/bold]",
        border_style="green"
    ))
    
    total_freed = 0
    
    # Dangling images
    if summary['dangling_images']:
        console.print(f"\n[cyan]Nalezeno {len(summary['dangling_images'])} dangling images "
                     f"({format_size(summary['images_size'])})[/]")
        if Confirm.ask("[yellow]Smazat všechny dangling images?[/]", default=False):
            with console.status("[bold red]Mažu dangling images...[/]"):
                deleted = clean_dangling_images(client, summary['dangling_images'])
            console.print(f"[green]✓ Smazáno {deleted} images, uvolněno {format_size(summary['images_size'])}[/]")
            total_freed += summary['images_size']
    else:
        console.print("\n[dim]Žádné dangling images k vyčištění.[/]")
    
    # Zastavené kontejnery
    if summary['stopped_containers']:
        console.print(f"\n[cyan]Nalezeno {len(summary['stopped_containers'])} zastavených kontejnerů "
                     f"({format_size(summary['containers_size'])})[/]")
        
        # Zobrazit seznam kontejnerů
        for container in summary['stopped_containers'][:5]:
            name = container.name or container.short_id
            image = container.image.tags[0] if container.image.tags else container.image.short_id
            console.print(f"  [dim]• {name} ({image})[/]")
        if len(summary['stopped_containers']) > 5:
            console.print(f"  [dim]... a dalších {len(summary['stopped_containers']) - 5}[/]")
        
        if Confirm.ask("[yellow]Smazat všechny zastavené kontejnery?[/]", default=False):
            with console.status("[bold red]Mažu zastavené kontejnery...[/]"):
                deleted = clean_stopped_containers(client, summary['stopped_containers'])
            console.print(f"[green]✓ Smazáno {deleted} kontejnerů, uvolněno {format_size(summary['containers_size'])}[/]")
            total_freed += summary['containers_size']
    else:
        console.print("\n[dim]Žádné zastavené kontejnery k vyčištění.[/]")
    
    # Nepoužívané volumes
    if summary['unused_volumes']:
        console.print(f"\n[cyan]Nalezeno {len(summary['unused_volumes'])} nepoužívaných volumes "
                     f"({format_size(summary['volumes_size'])})[/]")
        
        # Zobrazit seznam volumes
        for volume in summary['unused_volumes'][:5]:
            console.print(f"  [dim]• {volume.name[:50]}...[/]" if len(volume.name) > 50 
                         else f"  [dim]• {volume.name}[/]")
        if len(summary['unused_volumes']) > 5:
            console.print(f"  [dim]... a dalších {len(summary['unused_volumes']) - 5}[/]")
        
        if Confirm.ask("[yellow]Smazat všechny nepoužívané volumes?[/]", default=False):
            with console.status("[bold red]Mažu nepoužívané volumes...[/]"):
                deleted = clean_unused_volumes(client, summary['unused_volumes'])
            console.print(f"[green]✓ Smazáno {deleted} volumes, uvolněno {format_size(summary['volumes_size'])}[/]")
            total_freed += summary['volumes_size']
    else:
        console.print("\n[dim]Žádné nepoužívané volumes k vyčištění.[/]")
    
    # Build cache
    if summary['build_cache_size'] > 0:
        console.print(f"\n[cyan]Build cache zabírá {format_size(summary['build_cache_size'])}[/]")
        if Confirm.ask("[yellow]Vyčistit build cache?[/]", default=False):
            with console.status("[bold red]Čistím build cache...[/]"):
                freed = clean_build_cache(client)
            console.print(f"[green]✓ Build cache vyčištěna, uvolněno {format_size(freed)}[/]")
            total_freed += freed
    else:
        console.print("\n[dim]Build cache je prázdná.[/]")
    
    # Souhrn
    console.print()
    if total_freed > 0:
        console.print(Panel(
            f"[bold green]🎉 Celkem uvolněno: {format_size(total_freed)}[/bold green]",
            border_style="green"
        ))
    else:
        console.print(Panel(
            "[dim]Nebylo nic smazáno.[/dim]",
            border_style="dim"
        ))


def clean_all(client: docker.DockerClient, summary: dict):
    """Smaže vše najednou."""
    console.print(Panel(
        "[bold red]⚠️  POZOR: Tato akce smaže vše![/bold red]",
        border_style="red"
    ))
    
    if not Confirm.ask("[bold red]Opravdu chcete smazat VŠECHNO?[/]", default=False):
        console.print("[dim]Operace zrušena.[/]")
        return
    
    total_freed = 0
    
    with console.status("[bold red]Čistím Docker prostředí...[/]"):
        if summary['stopped_containers']:
            clean_stopped_containers(client, summary['stopped_containers'])
            total_freed += summary['containers_size']
        
        if summary['dangling_images']:
            clean_dangling_images(client, summary['dangling_images'])
            total_freed += summary['images_size']
        
        if summary['unused_volumes']:
            clean_unused_volumes(client, summary['unused_volumes'])
            total_freed += summary['volumes_size']
        
        if summary['build_cache_size'] > 0:
            freed = clean_build_cache(client)
            total_freed += freed
    
    console.print(Panel(
        f"[bold green]🎉 Hotovo! Celkem uvolněno: {format_size(total_freed)}[/bold green]",
        border_style="green"
    ))


def main():
    """Hlavní funkce."""
    try:
        client = get_docker_client()
        summary = display_summary(client)
        
        # Kontrola, zda je co čistit
        has_items = (
            summary['dangling_images'] or 
            summary['stopped_containers'] or 
            summary['unused_volumes'] or 
            summary['build_cache_size'] > 0
        )
        
        if not has_items:
            console.print(Panel(
                "[bold green]✨ Docker prostředí je čisté![/bold green]",
                border_style="green"
            ))
            return
        
        # Výběr režimu
        console.print("[bold]Vyberte režim čištění:[/bold]")
        console.print("  [cyan]1)[/] Interaktivní (vyberu, co chci smazat)")
        console.print("  [cyan]2)[/] Smazat vše najednou")
        console.print("  [cyan]3)[/] Ukončit bez mazání")
        console.print()
        
        choice = console.input("[bold]Vaše volba (1/2/3): [/]").strip()
        
        if choice == "1":
            interactive_menu(client, summary)
        elif choice == "2":
            clean_all(client, summary)
        else:
            console.print("[dim]Ukončuji bez mazání.[/]")
    
    except KeyboardInterrupt:
        console.print("\n[yellow]Přerušeno uživatelem.[/]")
        sys.exit(0)
    except Exception as e:
        console.print(f"[red bold]Neočekávaná chyba:[/] {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
