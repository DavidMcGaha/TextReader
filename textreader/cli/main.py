"""Main CLI entry point for TextReader."""

import click
from pathlib import Path

from textreader.config.manager import Config
from textreader.utils.logging import setup_logging, get_logger


@click.group()
@click.option('--config', type=click.Path(), help='Path to config file')
@click.option('--debug', is_flag=True, help='Enable debug logging')
@click.pass_context
def cli(ctx, config, debug):
    """TextReader - Convert text to audio and manage your audio library."""
    ctx.ensure_object(dict)
    
    # Initialize configuration
    ctx.obj['config'] = Config(config)
    
    # Setup logging
    log_level = 'DEBUG' if debug else ctx.obj['config'].get('logging.level', 'INFO')
    log_file = ctx.obj['config'].get_log_path()
    ctx.obj['logger'] = setup_logging(log_file, log_level)


@cli.command()
@click.argument('source', required=False)
@click.option('--text', help='Direct text input')
@click.option('--format', type=click.Choice(['auto', 'text', 'markdown', 'html', 'pdf', 'epub']), 
              default='auto', help='Input format')
@click.option('--title', help='Custom title for the audio')
@click.option('--output', type=click.Path(), help='Output directory')
@click.option('--engine', type=click.Choice(['pyttsx3', 'gtts']), help='TTS engine to use')
@click.option('--no-audio', is_flag=True, help='Extract only, do not generate audio')
@click.pass_context
def convert(ctx, source, text, format, title, output, engine, no_audio):
    """Convert text, URL, or file to audio.
    
    Examples:
        textreader convert https://example.com/article
        textreader convert document.pdf
        textreader convert --text "Hello world"
        cat article.md | textreader convert -
        textreader convert https://example.com --engine gtts
    """
    from textreader.core.extractors import ExtractionManager
    from textreader.core.audio_generator import AudioGenerator
    from rich.console import Console
    from rich.progress import Progress, SpinnerColumn, TextColumn
    from pathlib import Path
    import sys
    
    logger = get_logger()
    console = Console()
    config = ctx.obj['config']
    
    # Determine the source
    if text:
        actual_source = text
        actual_format = format if format != 'auto' else 'text'
    elif source:
        if source == '-':
            # Read from stdin
            actual_source = sys.stdin.read()
            actual_format = format if format != 'auto' else 'text'
        else:
            actual_source = source
            actual_format = None if format == 'auto' else format
    else:
        console.print("[red]Error: Must provide either SOURCE or --text[/red]", style="bold")
        ctx.exit(1)
    
    try:
        # Extract content
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            task = progress.add_task("Extracting content...", total=None)
            
            manager = ExtractionManager()
            content = manager.extract(
                actual_source, 
                format=actual_format,
                title=title
            )
            
            progress.update(task, completed=True)
        
        # Display extracted content info
        console.print("\n[green]✓ Content extracted successfully![/green]")
        console.print(f"[bold]Title:[/bold] {content.title}")
        if content.author:
            console.print(f"[bold]Author:[/bold] {content.author}")
        console.print(f"[bold]Source Type:[/bold] {content.source_type}")
        console.print(f"[bold]Text Length:[/bold] {len(content.text)} characters")
        
        if no_audio:
            console.print(f"\n[dim]Preview:[/dim]")
            console.print(content.text[:300] + "..." if len(content.text) > 300 else content.text)
            return
        
        # Generate audio
        console.print("\n[bold]Generating audio...[/bold]")
        
        # Determine output directory
        if output:
            output_dir = Path(output)
        else:
            output_dir = config.get_library_path() / "audio"
        
        output_dir.mkdir(parents=True, exist_ok=True)
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            task = progress.add_task("Converting to audio...", total=None)
            
            audio_gen = AudioGenerator(config.config)
            segments = audio_gen.generate_audio(
                content,
                output_dir,
                engine_name=engine
            )
            
            progress.update(task, completed=True)
        
        # Display results
        console.print("\n[green]✓ Audio generated successfully![/green]")
        
        total_duration = sum(s.duration_seconds or 0 for s in segments)
        console.print(f"[bold]Audio Files:[/bold] {len(segments)}")
        console.print(f"[bold]Total Duration:[/bold] {total_duration:.1f} seconds ({total_duration/60:.1f} minutes)")
        
        console.print("\n[bold]Files created:[/bold]")
        for i, segment in enumerate(segments, 1):
            size = segment.file_path.stat().st_size / 1024 / 1024  # MB
            console.print(f"  {i}. {segment.file_path.name} ({size:.1f} MB)")
        
        console.print(f"\n[dim]Saved to:[/dim] {output_dir}")
        
        # Add to library
        from textreader.core.library import LibraryItem, LibraryStorage
        
        library = LibraryStorage(
            config.get_metadata_path(),
            max_size_mb=config.get("library.max_total_size_mb", 500),
            auto_cleanup=config.get("library.auto_cleanup", True)
        )
        
        item = LibraryItem(
            title=content.title,
            author=content.author,
            source=content.source,
            source_type=content.source_type,
            audio_files=[str(s.file_path) for s in segments],
            total_duration_seconds=total_duration,
            metadata=content.metadata
        )
        
        library.add(item)
        console.print(f"\n[green]✓ Added to library with ID: {item.id}[/green]")
        
    except Exception as e:
        logger.error(f"Conversion failed: {e}", exc_info=True)
        console.print(f"[red]Error: {e}[/red]")
        ctx.exit(1)


@cli.command()
@click.argument('file', type=click.Path(exists=True), required=False)
@click.option('--urls', multiple=True, help='URLs to convert')
@click.pass_context
def batch(ctx, file, urls):
    """Batch convert multiple URLs or files.
    
    Examples:
        textreader batch urls.txt
        cat urls.txt | textreader batch -
        textreader batch --urls https://example.com/1 --urls https://example.com/2
    """
    from textreader.core.batch import BatchProcessor
    from rich.console import Console
    from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
    from rich.table import Table
    from pathlib import Path
    import sys
    
    logger = get_logger()
    console = Console()
    config = ctx.obj['config']
    
    # Collect URLs from different sources
    url_list = []
    
    if file:
        if file == '-':
            # Read from stdin
            url_list = [line.strip() for line in sys.stdin if line.strip() and not line.startswith('#')]
        else:
            url_list = BatchProcessor.load_urls_from_file(Path(file))
    
    if urls:
        url_list.extend(urls)
    
    if not url_list:
        console.print("[red]Error: No URLs provided[/red]")
        ctx.exit(1)
    
    console.print(f"[bold]Processing {len(url_list)} URLs...[/bold]\n")
    
    # Process URLs
    max_workers = config.get('batch.concurrent_downloads', 3)
    processor = BatchProcessor(max_workers=max_workers)
    
    results = []
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        console=console,
    ) as progress:
        task = progress.add_task("Processing URLs...", total=len(url_list))
        
        def update_progress(current, total, status):
            progress.update(task, completed=current, description=f"Processing... {status}")
        
        results = processor.process_urls(url_list, progress_callback=update_progress)
    
    # Display results
    console.print("\n[bold]Batch Processing Results:[/bold]\n")
    
    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("Status", style="dim", width=8)
    table.add_column("Source", overflow="fold")
    table.add_column("Title/Error", overflow="fold")
    
    success_count = 0
    for result in results:
        if result.success:
            success_count += 1
            status = "[green]✓ Success[/green]"
            info = result.content.title
        else:
            status = "[red]✗ Failed[/red]"
            info = result.error
        
        table.add_row(status, result.source[:60], info[:60])
    
    console.print(table)
    console.print(f"\n[bold]Summary:[/bold] {success_count}/{len(results)} successful")
    
    console.print("\n[yellow]🚧 Audio conversion feature coming soon![/yellow]")


@cli.command()
@click.option('--search', help='Search query')
@click.option('--tag', help='Filter by tag')
@click.option('--stats', is_flag=True, help='Show library statistics')
@click.pass_context
def list(ctx, search, tag, stats):
    """List items in audio library.
    
    Examples:
        textreader list
        textreader list --search "python"
        textreader list --tag "articles"
        textreader list --stats
    """
    from textreader.core.library import LibraryStorage
    from rich.console import Console
    from rich.table import Table
    
    logger = get_logger()
    console = Console()
    config = ctx.obj['config']
    
    library = LibraryStorage(
            config.get_metadata_path(),
            max_size_mb=config.get("library.max_total_size_mb", 500),
            auto_cleanup=config.get("library.auto_cleanup", True)
        )
    
    if stats:
        # Show statistics
        stats_data = library.get_stats()
        
        console.print("\n[bold]Library Statistics[/bold]\n")
        console.print(f"Total Items: {stats_data['total_items']}")
        console.print(f"Total Duration: {stats_data['total_duration_hours']:.1f} hours")
        console.print(f"Total Plays: {stats_data['total_plays']}")
        
        if stats_data['by_source_type']:
            console.print("\n[bold]By Source Type:[/bold]")
            for source_type, count in stats_data['by_source_type'].items():
                console.print(f"  {source_type}: {count}")
        
        return
    
    # Search or list all
    if search or tag:
        tags = [tag] if tag else None
        items = library.search(query=search, tags=tags)
    else:
        items = library.list_all()
    
    if not items:
        console.print("[yellow]No items found in library.[/yellow]")
        return
    
    # Display items in table
    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("ID", style="dim", width=8)
    table.add_column("Title", overflow="fold")
    table.add_column("Type", width=10)
    table.add_column("Duration", justify="right", width=10)
    table.add_column("Files", justify="right", width=6)
    table.add_column("Plays", justify="right", width=6)
    
    for item in items:
        duration_min = item.total_duration_seconds / 60
        table.add_row(
            item.id[:8],
            item.title or "Untitled",
            item.source_type or "unknown",
            f"{duration_min:.1f}m",
            str(len(item.audio_files)),
            str(item.play_count)
        )
    
    console.print(f"\n[bold]Library Items ({len(items)})[/bold]\n")
    console.print(table)


@cli.command()
@click.argument('item_id', required=False)
@click.option('--all', is_flag=True, help='Play all items in library')
@click.option('--resume/--no-resume', default=True, help='Resume from saved position')
@click.option('--search', help='Search and play first match')
@click.pass_context
def play(ctx, item_id, all, resume, search):
    """Play audio from library.
    
    Examples:
        textreader play                    # Play most recent
        textreader play <item-id>          # Play specific item
        textreader play --search "python"  # Search and play
        textreader play --all              # Play all items
    """
    from textreader.core.library import LibraryStorage
    from textreader.core.player import PlaybackManager
    from rich.console import Console
    from rich.progress import Progress, SpinnerColumn, TextColumn, TimeElapsedColumn
    import signal
    import sys
    
    logger = get_logger()
    console = Console()
    config = ctx.obj['config']
    
    library = LibraryStorage(
            config.get_metadata_path(),
            max_size_mb=config.get("library.max_total_size_mb", 500),
            auto_cleanup=config.get("library.auto_cleanup", True)
        )
    
    # Determine what to play
    items_to_play = []
    
    if search:
        # Search for items
        items_to_play = library.search(query=search)
        if not items_to_play:
            console.print(f"[yellow]No items found matching '{search}'[/yellow]")
            return
        console.print(f"[green]Found {len(items_to_play)} item(s)[/green]")
    elif all:
        # Play all items
        items_to_play = library.list_all()
    elif item_id:
        # Play specific item
        item = library.get(item_id)
        if not item:
            console.print(f"[red]Item not found: {item_id}[/red]")
            ctx.exit(1)
        items_to_play = [item]
    else:
        # Play most recent
        items_to_play = library.list_all()
        if items_to_play:
            # Sort by created_at descending
            items_to_play = sorted(items_to_play, key=lambda x: x.created_at, reverse=True)
            items_to_play = [items_to_play[0]]
    
    if not items_to_play:
        console.print("[yellow]No items to play[/yellow]")
        return
    
    # Create playback manager
    playback_manager = PlaybackManager(library)
    
    # Set up signal handler for graceful stop
    def signal_handler(sig, frame):
        console.print("\n[yellow]Stopping playback...[/yellow]")
        playback_manager.stop()
        playback_manager.cleanup()
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    
    try:
        # Play each item
        for i, item in enumerate(items_to_play, 1):
            console.print(f"\n[bold]Playing ({i}/{len(items_to_play)}):[/bold] {item.title}")
            
            if item.author:
                console.print(f"[dim]By: {item.author}[/dim]")
            
            duration_min = item.total_duration_seconds / 60
            console.print(f"[dim]Duration: {duration_min:.1f} minutes | Files: {len(item.audio_files)}[/dim]")
            
            if resume and item.current_position > 0:
                console.print(f"[yellow]Resuming from {item.current_position:.0f}s[/yellow]")
            
            console.print()
            
            # Play with progress display
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                TimeElapsedColumn(),
                console=console,
            ) as progress:
                task = progress.add_task("Playing...", total=None)
                
                def update_callback(session):
                    file_num = session.current_file_index + 1
                    total_files = session.total_files
                    pos = session.position
                    progress.update(
                        task, 
                        description=f"Playing file {file_num}/{total_files} - {pos:.0f}s"
                    )
                
                playback_manager.play_item(
                    item.id,
                    resume=resume,
                    update_callback=update_callback
                )
            
            console.print("[green]✓ Finished[/green]\n")
        
        console.print(f"[bold green]✓ Played {len(items_to_play)} item(s)[/bold green]")
        
    except Exception as e:
        logger.error(f"Playback error: {e}", exc_info=True)
        console.print(f"[red]Error: {e}[/red]")
    finally:
        playback_manager.cleanup()


@cli.command()
@click.option('--host', help='Web server host')
@click.option('--port', type=int, help='Web server port')
@click.option('--no-browser', is_flag=True, help='Don\'t open browser automatically')
@click.pass_context
def web(ctx, host, port, no_browser):
    """Start the web interface (PWA).
    
    Examples:
        textreader web
        textreader web --port 8000
        textreader web --host 192.168.1.100
    """
    config = ctx.obj['config']
    logger = get_logger()
    
    host = host or config.get('web.host', '0.0.0.0')
    port = port or config.get('web.port', 5000)
    
    logger.info(f"Starting web server on {host}:{port}")
    
    from rich.console import Console
    console = Console()
    
    console.print(f"\n[bold green]✓ Starting TextReader Web Interface[/bold green]\n")
    console.print(f"[bold]URL:[/bold] http://{host}:{port}")
    
    if host == '0.0.0.0':
        import socket
        local_ip = socket.gethostbyname(socket.gethostname())
        console.print(f"[bold]Local Network:[/bold] http://{local_ip}:{port}")
    
    console.print(f"\n[dim]Press Ctrl+C to stop[/dim]\n")
    
    # Open browser if requested
    if not no_browser:
        import webbrowser
        import threading
        def open_browser():
            import time
            time.sleep(1.5)
            webbrowser.open(f"http://localhost:{port}")
        threading.Thread(target=open_browser, daemon=True).start()
    
    # Start server
    try:
        import uvicorn
        from textreader.web.app import app
        
        uvicorn.run(
            app,
            host=host,
            port=port,
            log_level="warning"
        )
    except KeyboardInterrupt:
        console.print("\n[yellow]Server stopped[/yellow]")
    except Exception as e:
        logger.error(f"Web server error: {e}", exc_info=True)
        console.print(f"[red]Error: {e}[/red]")
        ctx.exit(1)


@cli.command()
@click.option('--show', is_flag=True, help='Show current configuration')
@click.option('--set', 'set_value', nargs=2, multiple=True, help='Set config value (key value)')
@click.pass_context
def config(ctx, show, set_value):
    """Manage configuration.
    
    Examples:
        textreader config --show
        textreader config --set tts.engine local
    """
    cfg = ctx.obj['config']
    
    if show:
        import json
        click.echo(json.dumps(cfg.config, indent=2))
    
    if set_value:
        for key, value in set_value:
            cfg.set(key, value)
            click.echo(f"Set {key} = {value}")


@cli.command()
@click.pass_context
def version(ctx):
    """Show version information."""
    from textreader import __version__
    click.echo(f"TextReader version {__version__}")


@cli.command()
@click.option('--device', help='Sync with specific device URL')
@click.option('--dry-run', is_flag=True, help='Show what would be synced without syncing')
@click.pass_context
def sync(ctx, device, dry_run):
    """Sync library with registered devices.
    
    Examples:
        textreader sync
        textreader sync --device http://192.168.1.100:5000
        textreader sync --dry-run
    """
    config = ctx.obj['config']
    logger = get_logger()
    
    from rich.console import Console
    from rich.table import Table
    from rich.progress import Progress, SpinnerColumn, TextColumn
    from textreader.core.library import LibraryStorage
    from textreader.core.sync import DeviceRegistry, SyncService
    
    console = Console()
    
    # Initialize services
    library = LibraryStorage(
            config.get_metadata_path(),
            max_size_mb=config.get("library.max_total_size_mb", 500),
            auto_cleanup=config.get("library.auto_cleanup", True)
        )
    registry = DeviceRegistry(str(config.get_device_registry_path()))
    sync_service = SyncService(library, registry)
    
    if device:
        # Sync with specific device
        # Find device by URL
        devices = [d for d in registry.get_all_devices() if d.url == device]
        if not devices:
            console.print(f"[red]Error: Device {device} not found in registry[/red]")
            console.print("[yellow]Add it first with:[/yellow] textreader devices add <url> <name>")
            ctx.exit(1)
        
        target_device = devices[0]
        
        with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}")) as progress:
            task = progress.add_task(f"Syncing with {target_device.name}...", total=None)
            success, diff = sync_service.sync_with_device(target_device, dry_run=dry_run)
        
        if not success:
            console.print(f"[red]✗ Sync failed with {target_device.name}[/red]")
            ctx.exit(1)
        
        # Show results
        console.print(f"\n[bold green]✓ Sync {'preview' if dry_run else 'complete'} with {target_device.name}[/bold green]\n")
        
        if diff.has_changes():
            console.print(f"[cyan]Items to pull:[/cyan] {len(diff.items_to_pull)}")
            console.print(f"[cyan]Items to push:[/cyan] {len(diff.items_to_push)}")
            console.print(f"[cyan]Items to update:[/cyan] {len(diff.items_to_update)}")
            if diff.conflicts:
                console.print(f"[yellow]Conflicts:[/yellow] {len(diff.conflicts)}")
        else:
            console.print("[dim]Libraries are already in sync[/dim]")
    
    else:
        # Sync with all devices
        devices = registry.get_all_devices()
        
        if not devices:
            console.print("[yellow]No devices registered. Add a device first:[/yellow]")
            console.print("  textreader devices add <url> <name>")
            ctx.exit(0)
        
        console.print(f"\n[bold]Syncing with {len(devices)} device(s)...[/bold]\n")
        
        results = sync_service.sync_all_devices(dry_run=dry_run)
        
        # Show summary table
        table = Table(title="Sync Summary")
        table.add_column("Device", style="cyan")
        table.add_column("Status", style="white")
        table.add_column("Pull", justify="right")
        table.add_column("Push", justify="right")
        table.add_column("Conflicts", justify="right")
        
        for device in devices:
            success, diff = results.get(device.id, (False, None))
            status = "✓" if success else "✗"
            status_style = "green" if success else "red"
            
            if diff:
                table.add_row(
                    device.name,
                    f"[{status_style}]{status}[/{status_style}]",
                    str(len(diff.items_to_pull)),
                    str(len(diff.items_to_push)),
                    str(len(diff.conflicts))
                )
            else:
                table.add_row(device.name, f"[{status_style}]{status}[/{status_style}]", "-", "-", "-")
        
        console.print(table)
        
        if dry_run:
            console.print("\n[dim]This was a dry run. Run without --dry-run to perform sync.[/dim]")


@cli.command()
@click.argument('action', type=click.Choice(['list', 'add', 'remove']), required=False, default='list')
@click.argument('args', nargs=-1)
@click.pass_context
def devices(ctx, action, args):
    """Manage sync devices.
    
    Examples:
        textreader devices
        textreader devices list
        textreader devices add http://192.168.1.100:5000 "My Phone"
        textreader devices remove <device-id>
    """
    config = ctx.obj['config']
    logger = get_logger()
    
    from rich.console import Console
    from rich.table import Table
    from textreader.core.sync import DeviceRegistry
    
    console = Console()
    registry = DeviceRegistry(str(config.get_device_registry_path()))
    
    if action == 'list':
        # List devices
        devices_list = registry.get_all_devices()
        
        console.print(f"\n[bold]This Device:[/bold]")
        console.print(f"  ID: {registry.get_device_id()}")
        console.print(f"  Name: {registry.get_device_name()}")
        
        if not devices_list:
            console.print("\n[yellow]No devices registered yet[/yellow]")
            console.print("\n[dim]Add a device with:[/dim]")
            console.print("  textreader devices add <url> <name>")
        else:
            console.print(f"\n[bold]Registered Devices ({len(devices_list)}):[/bold]\n")
            
            table = Table()
            table.add_column("Name", style="cyan")
            table.add_column("URL", style="blue")
            table.add_column("ID", style="dim")
            table.add_column("Last Sync", style="green")
            
            for device in devices_list:
                last_sync = device.last_sync or "Never"
                if device.last_sync:
                    from datetime import datetime
                    dt = datetime.fromisoformat(device.last_sync)
                    last_sync = dt.strftime("%Y-%m-%d %H:%M")
                
                table.add_row(device.name, device.url, device.id[:8] + "...", last_sync)
            
            console.print(table)
    
    elif action == 'add':
        # Add device
        if len(args) < 2:
            console.print("[red]Error: Missing arguments[/red]")
            console.print("Usage: textreader devices add <url> <name>")
            ctx.exit(1)
        
        url = args[0]
        name = " ".join(args[1:])
        
        from textreader.core.library import LibraryStorage
        from textreader.core.sync import SyncService
        
        library = LibraryStorage(
            config.get_metadata_path(),
            max_size_mb=config.get("library.max_total_size_mb", 500),
            auto_cleanup=config.get("library.auto_cleanup", True)
        )
        sync_service = SyncService(library, registry)
        
        console.print(f"\n[dim]Connecting to {url}...[/dim]")
        
        # Try handshake
        remote_info = sync_service.handshake_with_device(url)
        if not remote_info:
            console.print(f"[red]✗ Could not connect to device at {url}[/red]")
            console.print("[yellow]Make sure the device is online and TextReader web server is running[/yellow]")
            ctx.exit(1)
        
        # Add device
        device = registry.add_device(name, url)
        console.print(f"[green]✓ Added device:[/green] {device.name}")
        console.print(f"  URL: {device.url}")
        console.print(f"  ID: {device.id}")
    
    elif action == 'remove':
        # Remove device
        if len(args) < 1:
            console.print("[red]Error: Missing device ID[/red]")
            console.print("Usage: textreader devices remove <device-id>")
            ctx.exit(1)
        
        device_id = args[0]
        
        # Find device (support partial ID match)
        devices_list = registry.get_all_devices()
        matching = [d for d in devices_list if d.id.startswith(device_id)]
        
        if not matching:
            console.print(f"[red]Error: Device '{device_id}' not found[/red]")
            ctx.exit(1)
        
        if len(matching) > 1:
            console.print(f"[yellow]Ambiguous ID. Multiple devices match:[/yellow]")
            for d in matching:
                console.print(f"  {d.id} - {d.name}")
            ctx.exit(1)
        
        device = matching[0]
        success = registry.remove_device(device.id)
        
        if success:
            console.print(f"[green]✓ Removed device:[/green] {device.name}")
        else:
            console.print(f"[red]✗ Failed to remove device[/red]")
            ctx.exit(1)


@cli.command()
@click.argument('action', type=click.Choice(['start', 'stop', 'status']), required=False, default='status')
@click.option('--daemon', is_flag=True, help='Run in foreground (blocking)')
@click.option('--scan', is_flag=True, help='Scan existing files on start')
@click.pass_context
def watch(ctx, action, daemon, scan):
    """Manage file watcher for auto-conversion.
    
    Examples:
        textreader watch start
        textreader watch start --scan
        textreader watch --daemon
        textreader watch status
        textreader watch stop
    """
    config = ctx.obj['config']
    logger = get_logger()
    
    from rich.console import Console
    from textreader.core.library import LibraryStorage
    from textreader.core.watcher import WatcherManager
    
    console = Console()
    
    # Check if watcher is enabled
    if not config.get('watcher.enabled', False) and action != 'status':
        console.print("[yellow]⚠ File watcher is disabled in configuration[/yellow]")
        console.print("\nTo enable:")
        console.print("  1. Edit ~/.textreader/config.json")
        console.print("  2. Set watcher.enabled = true")
        console.print("  3. Configure watch_paths")
        ctx.exit(1)
    
    library = LibraryStorage(
            config.get_metadata_path(),
            max_size_mb=config.get("library.max_total_size_mb", 500),
            auto_cleanup=config.get("library.auto_cleanup", True)
        )
    watcher_manager = WatcherManager(config.config, library)
    
    if action == 'start' or daemon:
        watch_paths = config.get('watcher.watch_paths', [])
        if not watch_paths:
            console.print("[red]✗ No watch paths configured[/red]")
            console.print("\nAdd watch paths to config:")
            console.print('  "watcher": {')
            console.print('    "enabled": true,')
            console.print('    "watch_paths": ["~/Downloads", "~/Documents/Articles"]')
            console.print('  }')
            ctx.exit(1)
        
        console.print("\n[bold green]Starting File Watcher[/bold green]\n")
        console.print(f"[cyan]Watch paths:[/cyan]")
        for path in watch_paths:
            console.print(f"  • {path}")
        
        file_types = config.get('watcher.file_types', ['pdf', 'epub', 'txt', 'md'])
        console.print(f"\n[cyan]File types:[/cyan] {', '.join(file_types)}")
        
        if daemon:
            console.print("\n[dim]Running in foreground mode. Press Ctrl+C to stop.[/dim]\n")
            try:
                watcher_manager.run_daemon()
            except KeyboardInterrupt:
                console.print("\n[yellow]Watcher stopped[/yellow]")
        else:
            watcher_manager.start(scan_existing=scan)
            console.print("\n[green]✓ Watcher started[/green]")
            console.print("[dim]Note: Watcher runs in background. Use 'textreader watch stop' to stop it.[/dim]")
            if scan:
                console.print("[dim]Scanning existing files...[/dim]")
    
    elif action == 'stop':
        console.print("[yellow]Stopping file watcher...[/yellow]")
        watcher_manager.stop()
        console.print("[green]✓ Watcher stopped[/green]")
    
    elif action == 'status':
        status = watcher_manager.get_status()
        console.print(f"\n[bold]File Watcher Status[/bold]\n")
        
        if status.get('running'):
            console.print("[green]● Running[/green]\n")
            console.print(f"[cyan]Watch paths:[/cyan]")
            for path in status.get('watch_paths', []):
                console.print(f"  • {path}")
            console.print(f"\n[cyan]Extensions:[/cyan] {', '.join(status.get('allowed_extensions', []))}")
            console.print(f"[cyan]Recursive:[/cyan] {status.get('recursive', False)}")
            console.print(f"[cyan]Processed files:[/cyan] {status.get('processed_count', 0)}")
        else:
            console.print("[dim]○ Not running[/dim]\n")
            if not config.get('watcher.enabled', False):
                console.print("[yellow]Watcher is disabled in configuration[/yellow]")
            else:
                console.print("Start with: [cyan]textreader watch start[/cyan]")


@cli.command()
@click.argument('action', type=click.Choice(['create', 'list', 'revoke']), required=False, default='list')
@click.argument('args', nargs=-1)
@click.pass_context
def apikey(ctx, action, args):
    """Manage API keys for webhook access.
    
    Examples:
        textreader apikey list
        textreader apikey create "My Integration"
        textreader apikey revoke <key-id>
    """
    config = ctx.obj['config']
    logger = get_logger()
    
    from rich.console import Console
    from rich.table import Table
    from textreader.core.jobs import APIKeyManager
    
    console = Console()
    
    keys_path = config.config.get('api', {}).get('keys_path', '~/.textreader/api_keys.json')
    api_key_manager = APIKeyManager(str(keys_path))
    
    if action == 'create':
        # Create new API key
        name = " ".join(args) if args else "Unnamed Key"
        
        raw_key, api_key = api_key_manager.create_key(name)
        
        console.print(f"\n[bold green]✓ API Key Created[/bold green]\n")
        console.print(f"[yellow]⚠ Save this key securely! It will not be shown again.[/yellow]\n")
        console.print(f"[bold]API Key:[/bold] {raw_key}")
        console.print(f"[bold]Key ID:[/bold] {api_key.key_id}")
        console.print(f"[bold]Name:[/bold] {api_key.name}")
        console.print(f"\n[dim]Use this key in the Authorization header:[/dim]")
        console.print(f'[dim]Authorization: Bearer {raw_key}[/dim]')
    
    elif action == 'list':
        # List API keys
        keys = api_key_manager.list_keys()
        
        if not keys:
            console.print("\n[yellow]No API keys created yet[/yellow]")
            console.print("\n[dim]Create one with:[/dim] textreader apikey create <name>")
        else:
            console.print(f"\n[bold]API Keys ({len(keys)}):[/bold]\n")
            
            table = Table()
            table.add_column("Key ID", style="cyan")
            table.add_column("Name", style="white")
            table.add_column("Created", style="dim")
            table.add_column("Last Used", style="green")
            table.add_column("Status", style="white")
            
            for key in keys:
                from datetime import datetime
                created = datetime.fromisoformat(key.created_at).strftime("%Y-%m-%d")
                last_used = "Never"
                if key.last_used:
                    last_used = datetime.fromisoformat(key.last_used).strftime("%Y-%m-%d %H:%M")
                
                status = "[red]Revoked[/red]" if key.revoked else "[green]Active[/green]"
                
                table.add_row(key.key_id, key.name, created, last_used, status)
            
            console.print(table)
    
    elif action == 'revoke':
        # Revoke API key
        if not args:
            console.print("[red]Error: Missing key ID[/red]")
            console.print("Usage: textreader apikey revoke <key-id>")
            ctx.exit(1)
        
        key_id = args[0]
        
        # Find key (support partial ID)
        keys = api_key_manager.list_keys()
        matching = [k for k in keys if k.key_id.startswith(key_id)]
        
        if not matching:
            console.print(f"[red]Error: API key '{key_id}' not found[/red]")
            ctx.exit(1)
        
        if len(matching) > 1:
            console.print(f"[yellow]Ambiguous ID. Multiple keys match:[/yellow]")
            for k in matching:
                console.print(f"  {k.key_id} - {k.name}")
            ctx.exit(1)
        
        key = matching[0]
        success = api_key_manager.revoke_key(key.key_id)
        
        if success:
            console.print(f"[green]✓ Revoked API key:[/green] {key.name} ({key.key_id})")
        else:
            console.print(f"[red]✗ Failed to revoke API key[/red]")
            ctx.exit(1)


@cli.group()
@click.pass_context
def feeds(ctx):
    """Manage RSS feed subscriptions."""
    pass


@feeds.command('add')
@click.argument('url')
@click.option('--title', help='Feed title (auto-detected if not provided)')
@click.option('--tag', multiple=True, help='Tags for categorization')
@click.option('--interval', type=int, default=3600, help='Check interval in seconds (default: 3600)')
@click.option('--engine', type=click.Choice(['pyttsx3', 'gtts']), default='gtts', help='TTS engine')
@click.option('--no-auto-convert', is_flag=True, help='Disable automatic conversion')
@click.pass_context
def feeds_add(ctx, url, title, tag, interval, engine, no_auto_convert):
    """Add a new RSS feed subscription.
    
    Examples:
        textreader feeds add https://blog.example.com/feed.xml
        textreader feeds add https://news.site.com/rss --title "Tech News" --tag technology
        textreader feeds add https://blog.com/feed --interval 1800 --engine pyttsx3
    """
    from textreader.core.feeds import FeedManager, FeedMonitor
    from rich.console import Console
    from rich.progress import Progress, SpinnerColumn, TextColumn
    
    console = Console()
    config = ctx.obj['config']
    
    # Initialize feed manager
    feeds_path = Path(config.get('api.feeds_path', '~/.textreader/feeds.json')).expanduser()
    feed_manager = FeedManager(feeds_path)
    feed_monitor = FeedMonitor(feed_manager)
    
    # Validate feed URL first
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console
    ) as progress:
        progress.add_task(f"Validating feed URL...", total=None)
        validation = feed_monitor.check_feed_validity(url)
    
    if not validation['valid']:
        console.print(f"[red]✗ Invalid feed URL:[/red] {validation['error']}")
        ctx.exit(1)
    
    # Use detected title if not provided
    if not title:
        title = validation['title']
    
    # Add feed
    try:
        feed = feed_manager.add_feed(
            url=url,
            title=title,
            tags=[t for t in tag] if tag else [],
            check_interval=interval,
            auto_convert=not no_auto_convert,
            engine=engine
        )
        
        console.print(f"[green]✓ Added feed:[/green] {feed.title}")
        console.print(f"  URL: {feed.url}")
        console.print(f"  ID: {feed.feed_id}")
        console.print(f"  Entries: {validation['entry_count']}")
        console.print(f"  Check interval: {feed.check_interval}s")
        console.print(f"  Auto-convert: {feed.auto_convert}")
        if feed.tags:
            console.print(f"  Tags: {', '.join(feed.tags)}")
    
    except ValueError as e:
        console.print(f"[red]✗ Error:[/red] {e}")
        ctx.exit(1)


@feeds.command('list')
@click.option('--enabled-only', is_flag=True, help='Show only enabled feeds')
@click.option('--tag', help='Filter by tag')
@click.pass_context
def feeds_list(ctx, enabled_only, tag):
    """List all RSS feed subscriptions."""
    from textreader.core.feeds import FeedManager
    from rich.console import Console
    from rich.table import Table
    
    console = Console()
    config = ctx.obj['config']
    
    feeds_path = Path(config.get('api.feeds_path', '~/.textreader/feeds.json')).expanduser()
    feed_manager = FeedManager(feeds_path)
    
    feeds = feed_manager.list_feeds(enabled_only=enabled_only, tag=tag)
    
    if not feeds:
        console.print("[yellow]No feeds found[/yellow]")
        return
    
    table = Table(title=f"RSS Feed Subscriptions ({len(feeds)} feeds)")
    table.add_column("ID", style="cyan")
    table.add_column("Title", style="white")
    table.add_column("Status", style="green")
    table.add_column("Last Checked", style="blue")
    table.add_column("Tags", style="magenta")
    
    for feed in feeds:
        status = "✓ Enabled" if feed.enabled else "✗ Disabled"
        status_style = "green" if feed.enabled else "red"
        last_checked = feed.last_checked or "Never"
        if feed.last_checked:
            # Show relative time
            from datetime import datetime
            try:
                checked_dt = datetime.fromisoformat(feed.last_checked)
                now = datetime.utcnow()
                delta = now - checked_dt
                if delta.seconds < 3600:
                    last_checked = f"{delta.seconds // 60}m ago"
                elif delta.seconds < 86400:
                    last_checked = f"{delta.seconds // 3600}h ago"
                else:
                    last_checked = f"{delta.days}d ago"
            except:
                pass
        
        tags_str = ", ".join(feed.tags) if feed.tags else "-"
        
        table.add_row(
            feed.feed_id[:8],
            feed.title[:50],
            f"[{status_style}]{status}[/{status_style}]",
            last_checked,
            tags_str
        )
    
    console.print(table)
    console.print(f"\n[dim]Use 'textreader feeds info <id>' for details[/dim]")


@feeds.command('remove')
@click.argument('feed_id')
@click.pass_context
def feeds_remove(ctx, feed_id):
    """Remove an RSS feed subscription."""
    from textreader.core.feeds import FeedManager
    from rich.console import Console
    
    console = Console()
    config = ctx.obj['config']
    
    feeds_path = Path(config.get('api.feeds_path', '~/.textreader/feeds.json')).expanduser()
    feed_manager = FeedManager(feeds_path)
    
    # Find matching feeds (allow partial ID)
    all_feeds = feed_manager.list_feeds()
    matching = [f for f in all_feeds if f.feed_id.startswith(feed_id)]
    
    if not matching:
        console.print(f"[red]✗ Feed not found:[/red] {feed_id}")
        ctx.exit(1)
    
    if len(matching) > 1:
        console.print(f"[yellow]Ambiguous ID. Multiple feeds match:[/yellow]")
        for f in matching:
            console.print(f"  {f.feed_id} - {f.title}")
        ctx.exit(1)
    
    feed = matching[0]
    success = feed_manager.remove_feed(feed.feed_id)
    
    if success:
        console.print(f"[green]✓ Removed feed:[/green] {feed.title} ({feed.feed_id})")
    else:
        console.print(f"[red]✗ Failed to remove feed[/red]")
        ctx.exit(1)


@feeds.command('check')
@click.argument('feed_id', required=False)
@click.option('--all', 'check_all', is_flag=True, help='Check all feeds')
@click.pass_context
def feeds_check(ctx, feed_id, check_all):
    """Manually check feed(s) for new entries.
    
    Examples:
        textreader feeds check abc123          # Check specific feed
        textreader feeds check --all           # Check all feeds
    """
    from textreader.core.feeds import FeedManager, FeedMonitor
    from rich.console import Console
    from rich.progress import Progress, SpinnerColumn, TextColumn
    
    console = Console()
    config = ctx.obj['config']
    
    feeds_path = Path(config.get('api.feeds_path', '~/.textreader/feeds.json')).expanduser()
    feed_manager = FeedManager(feeds_path)
    feed_monitor = FeedMonitor(feed_manager)
    
    if check_all:
        feeds = feed_manager.list_feeds(enabled_only=True)
        if not feeds:
            console.print("[yellow]No enabled feeds found[/yellow]")
            return
        
        console.print(f"Checking {len(feeds)} feeds...")
        
        for feed in feeds:
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console
            ) as progress:
                progress.add_task(f"Checking {feed.title}...", total=None)
                result = feed_monitor.check_feed(feed.feed_id)
            
            if result['checked']:
                console.print(f"[green]✓ {feed.title}:[/green] {result['new_entries']} new entries")
            else:
                console.print(f"[red]✗ {feed.title}:[/red] {result.get('error', 'Unknown error')}")
    
    elif feed_id:
        # Find matching feed
        all_feeds = feed_manager.list_feeds()
        matching = [f for f in all_feeds if f.feed_id.startswith(feed_id)]
        
        if not matching:
            console.print(f"[red]✗ Feed not found:[/red] {feed_id}")
            ctx.exit(1)
        
        if len(matching) > 1:
            console.print(f"[yellow]Ambiguous ID. Multiple feeds match:[/yellow]")
            for f in matching:
                console.print(f"  {f.feed_id} - {f.title}")
            ctx.exit(1)
        
        feed = matching[0]
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            progress.add_task(f"Checking {feed.title}...", total=None)
            result = feed_monitor.check_feed(feed.feed_id)
        
        if result['checked']:
            console.print(f"[green]✓ Found {result['new_entries']} new entries[/green]")
            
            if result['entries']:
                console.print("\nNew entries:")
                for entry in result['entries']:
                    status = "✓" if entry.get('processed') else "✗"
                    console.print(f"  {status} {entry['title']}")
                    if entry.get('job_id'):
                        console.print(f"    Job ID: {entry['job_id']}")
        else:
            console.print(f"[red]✗ Error:[/red] {result.get('error', 'Unknown error')}")
    
    else:
        console.print("[yellow]Specify a feed ID or use --all[/yellow]")
        ctx.exit(1)


@feeds.command('enable')
@click.argument('feed_id')
@click.pass_context
def feeds_enable(ctx, feed_id):
    """Enable a feed subscription."""
    from textreader.core.feeds import FeedManager
    from rich.console import Console
    
    console = Console()
    config = ctx.obj['config']
    
    feeds_path = Path(config.get('api.feeds_path', '~/.textreader/feeds.json')).expanduser()
    feed_manager = FeedManager(feeds_path)
    
    all_feeds = feed_manager.list_feeds()
    matching = [f for f in all_feeds if f.feed_id.startswith(feed_id)]
    
    if not matching:
        console.print(f"[red]✗ Feed not found:[/red] {feed_id}")
        ctx.exit(1)
    
    feed = matching[0]
    feed_manager.update_feed(feed.feed_id, enabled=True)
    console.print(f"[green]✓ Enabled feed:[/green] {feed.title}")


@feeds.command('disable')
@click.argument('feed_id')
@click.pass_context
def feeds_disable(ctx, feed_id):
    """Disable a feed subscription."""
    from textreader.core.feeds import FeedManager
    from rich.console import Console
    
    console = Console()
    config = ctx.obj['config']
    
    feeds_path = Path(config.get('api.feeds_path', '~/.textreader/feeds.json')).expanduser()
    feed_manager = FeedManager(feeds_path)
    
    all_feeds = feed_manager.list_feeds()
    matching = [f for f in all_feeds if f.feed_id.startswith(feed_id)]
    
    if not matching:
        console.print(f"[red]✗ Feed not found:[/red] {feed_id}")
        ctx.exit(1)
    
    feed = matching[0]
    feed_manager.update_feed(feed.feed_id, enabled=False)
    console.print(f"[yellow]✓ Disabled feed:[/yellow] {feed.title}")


@cli.command()
@click.option('--force', is_flag=True, help='Force cleanup even if under size limit')
@click.pass_context
def cleanup(ctx, force):
    """Clean up library to stay under size limit.
    
    Removes oldest files when library exceeds configured size limit (default: 500MB).
    
    Examples:
        textreader cleanup             # Cleanup if over limit
        textreader cleanup --force     # Cleanup even if under limit
    """
    from rich.console import Console
    from rich.progress import Progress, SpinnerColumn, TextColumn
    from textreader.core.library import LibraryStorage
    
    console = Console()
    config = ctx.obj['config']
    
    library = LibraryStorage(
        config.get_metadata_path(),
        max_size_mb=config.get("library.max_total_size_mb", 500),
        auto_cleanup=config.get("library.auto_cleanup", True)
    )
    
    # Show current stats
    total_size = library.get_total_size()
    size_mb = total_size / (1024 * 1024)
    max_mb = library.max_size_bytes / (1024 * 1024)
    percentage = (total_size / library.max_size_bytes) * 100 if library.max_size_bytes > 0 else 0
    
    console.print("\n[bold]Library Storage Status[/bold]\n")
    console.print(f"Current size: {size_mb:.1f} MB / {max_mb:.1f} MB ({percentage:.1f}%)")
    
    items_count = len(library.list_all())
    console.print(f"Total items: {items_count}")
    
    if total_size <= library.max_size_bytes and not force:
        console.print("\n[green]✓ Library is within size limit. No cleanup needed.[/green]")
        console.print("\n[dim]Use --force to cleanup anyway[/dim]")
        return
    
    # Perform cleanup
    console.print("\n[yellow]⚠ Cleaning up old files...[/yellow]\n")
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console
    ) as progress:
        progress.add_task("Cleaning up library...", total=None)
        result = library.cleanup(force=force)
    
    if result['cleaned']:
        console.print(f"[green]✓ Cleanup complete[/green]")
        console.print(f"\nDeleted: {result['items_deleted']} items")
        console.print(f"Freed: {result['size_freed_mb']:.1f} MB")
        console.print(f"New size: {result['new_size_mb']:.1f} MB / {result['max_size_mb']:.1f} MB")
    else:
        console.print(f"[yellow]No cleanup needed[/yellow]")
        console.print(f"Reason: {result.get('reason', 'unknown')}")


@cli.command()
@click.argument('action', type=click.Choice(['enable', 'disable', 'add-user', 'remove-user', 'list-users', 'status']))
@click.argument('args', nargs=-1)
@click.pass_context
def auth(ctx, action, args):
    """Manage authentication for web access.
    
    Examples:
        textreader auth enable                    # Enable authentication
        textreader auth disable                   # Disable authentication
        textreader auth add-user alice mypass123  # Add user with password
        textreader auth remove-user alice         # Remove user
        textreader auth list-users                # List all users
        textreader auth status                    # Show auth status
    """
    from rich.console import Console
    from rich.table import Table
    import hashlib
    
    console = Console()
    config = ctx.obj['config']
    
    if action == 'enable':
        config.set('auth.enabled', True)
        console.print("[green]✓ Authentication enabled[/green]")
        console.print("\n[yellow]⚠ Make sure to add users with:[/yellow]")
        console.print("  textreader auth add-user <username> <password>")
    
    elif action == 'disable':
        config.set('auth.enabled', False)
        console.print("[yellow]⚠ Authentication disabled[/yellow]")
        console.print("[dim]Anyone can access the application[/dim]")
    
    elif action == 'add-user':
        if len(args) < 2:
            console.print("[red]Error: Missing username or password[/red]")
            console.print("Usage: textreader auth add-user <username> <password>")
            ctx.exit(1)
        
        username = args[0]
        password = args[1]
        
        # Hash password
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        
        # Get current users
        allowed_users = config.get('auth.allowed_users', {})
        allowed_users[username] = password_hash
        
        config.set('auth.allowed_users', allowed_users)
        
        console.print(f"[green]✓ Added user:[/green] {username}")
        console.print(f"\n[dim]Password: {password}[/dim]")
        console.print("[yellow]⚠ Store this password securely![/yellow]")
    
    elif action == 'remove-user':
        if len(args) < 1:
            console.print("[red]Error: Missing username[/red]")
            console.print("Usage: textreader auth remove-user <username>")
            ctx.exit(1)
        
        username = args[0]
        allowed_users = config.get('auth.allowed_users', {})
        
        if username in allowed_users:
            del allowed_users[username]
            config.set('auth.allowed_users', allowed_users)
            console.print(f"[green]✓ Removed user:[/green] {username}")
        else:
            console.print(f"[red]✗ User not found:[/red] {username}")
            ctx.exit(1)
    
    elif action == 'list-users':
        allowed_users = config.get('auth.allowed_users', {})
        
        if not allowed_users:
            console.print("[yellow]No users configured[/yellow]")
            console.print("\n[dim]Add users with:[/dim] textreader auth add-user <username> <password>")
        else:
            console.print(f"\n[bold]Configured Users ({len(allowed_users)}):[/bold]\n")
            
            table = Table()
            table.add_column("Username", style="cyan")
            table.add_column("Password Hash", style="dim")
            
            for username, pwd_hash in allowed_users.items():
                table.add_row(username, pwd_hash[:16] + "...")
            
            console.print(table)
    
    elif action == 'status':
        enabled = config.get('auth.enabled', False)
        require_api = config.get('auth.require_auth_for_api', True)
        require_web = config.get('auth.require_auth_for_web', False)
        users = config.get('auth.allowed_users', {})
        
        console.print("\n[bold]Authentication Status[/bold]\n")
        console.print(f"Enabled: {'[green]Yes[/green]' if enabled else '[red]No[/red]'}")
        console.print(f"Require API auth: {'[green]Yes[/green]' if require_api else '[yellow]No[/yellow]'}")
        console.print(f"Require web auth: {'[green]Yes[/green]' if require_web else '[yellow]No[/yellow]'}")
        console.print(f"Configured users: {len(users)}")
        
        if enabled and len(users) == 0:
            console.print("\n[red]⚠ Warning: Authentication enabled but no users configured![/red]")
            console.print("[dim]Add users with: textreader auth add-user <username> <password>[/dim]")


def main():
    """Main entry point."""
    cli(obj={})


if __name__ == '__main__':
    main()

